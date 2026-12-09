import duckdb
import omegaconf

from athena_iceberg_destination.exceptions import (
    AthenaIcebergDestinationError,
)
from hermes.destinations.utils import BaseDestination
from hermes.logging_utils import get_logger
from hermes.settings import ATHENA_ICEBERG_ANTE_PROCESS_MSG

logger = get_logger()


class AthenaIcebergDestination(BaseDestination):
    """Destination connector for Apache Iceberg tables in AWS Glue (queryable from Athena),
    written through DuckDB's iceberg extension."""

    extensions = ("httpfs", "aws", "iceberg")
    catalog_alias = "hermes_glue"

    def __init__(self, destination_config: omegaconf.dictconfig.DictConfig):
        """Create an instance of the connector

        Args:
            destination_config (omegaconf.dictconfig.DictConfig): configuration for the destination
        """
        self.config = destination_config.config
        self.name = destination_config.name
        self.data_stage = "processed"
        self.temp_path = self.config.temp_path
        self.glue_database = self.config.glue_database
        self.table_location = self.config.table_location
        self.workgroup = self.config.get("workgroup", "primary")
        # Glue catalog id (AWS account id) used by ATTACH ... ENDPOINT_TYPE glue
        self.account_id = self.config.get("account_id")

    def _get_full_table_location(self, source_name: str, source_table_name: str) -> str:
        """Return full table path

        Args:
            source_name (str): name of the source
            source_table_name (str): name of the source table

        Returns:
            str: full table path
        """
        table_location = f"{self.table_location}/{source_name}/{source_table_name}/"
        return table_location

    def _get_full_temp_path(self, source_name: str, source_table_name: str) -> str:
        """Return full temp path

        Args:
            source_name (str): name of the source
            source_table_name (str): name of the source table

        Returns:
            str: full temp path
        """
        temp_path = f"{self.temp_path}/{source_name}/{source_table_name}/"
        return temp_path

    def _attach_catalog(self, con: duckdb.DuckDBPyConnection) -> None:
        attached = con.execute(
            "SELECT count(*) FROM duckdb_databases() WHERE database_name = ?",
            [self.catalog_alias],
        ).fetchone()[0]
        if not attached:
            con.execute(
                f"ATTACH '{self.account_id}' AS {self.catalog_alias} "
                "(TYPE iceberg, ENDPOINT_TYPE glue)"
            )

    def _table_exists(self, con: duckdb.DuckDBPyConnection, table: str) -> bool:
        return bool(
            con.execute(
                "SELECT count(*) FROM duckdb_tables() "
                "WHERE database_name = ? AND schema_name = ? AND table_name = ?",
                [self.catalog_alias, self.glue_database, table],
            ).fetchone()[0]
        )

    def load(
        self,
        source_name: str,
        source_table_name: str,
        data: duckdb.DuckDBPyRelation,
        con: duckdb.DuckDBPyConnection,
    ):
        """Load data outputs of extract connector to destination

        Args:
            source_name (str): name of the source
            source_table_name (str): name of the source table
            data (duckdb.DuckDBPyRelation): data to load
            con (duckdb.DuckDBPyConnection): run connection

        Raises:
            AthenaIcebergDestinationError: if any exception is raised during load to destination
        """
        # TODO: Determine how source is used (dedicated Glue database or use it as prefix in table name)
        table_location = self._get_full_table_location(source_name, source_table_name)
        temp_path = self._get_full_temp_path(source_name, source_table_name)
        # Logging Ante
        formated_ante_msg = ATHENA_ICEBERG_ANTE_PROCESS_MSG.format(
            glue_database=self.glue_database,
            glue_table=source_table_name,
            table_location=table_location,
            temp_path=temp_path,
        )
        logger.info(formated_ante_msg)
        view_name = "_hermes_in"
        try:
            self._attach_catalog(con)
            data.create_view(view_name, replace=True)
            full_name = f"{self.catalog_alias}.{self.glue_database}.{source_table_name}"
            if self._table_exists(con, source_table_name):
                con.execute(f"INSERT INTO {full_name} SELECT * FROM {view_name}")
            else:
                con.execute(f"CREATE TABLE {full_name} AS SELECT * FROM {view_name}")
        except Exception as e:
            raise AthenaIcebergDestinationError(
                glue_database=self.glue_database,
                glue_table=source_table_name,
                table_location=table_location,
                temp_path=temp_path,
                process_step="load to",
                error=str(e),
            )
