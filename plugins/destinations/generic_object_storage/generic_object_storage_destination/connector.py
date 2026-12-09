import abc
import datetime

import duckdb
import omegaconf

from generic_object_storage_destination.exceptions import ObjectStorageDestinationError
from hermes.destinations.utils import BaseDestination


COPY_OPTIONS = {
    "parquet": "(FORMAT parquet, COMPRESSION zstd)",
    "csv": "(FORMAT csv, HEADER)",
    "json": "(FORMAT json, ARRAY true)",
}


class ObjectStorageDestination(BaseDestination):
    """Destination connector for Object Storage services.

    Included services :
    - Google Cloud Storage
    - AWS S3
    """

    def __init__(self, destination_config: omegaconf.dictconfig.DictConfig):
        """Create an instance of the connector

        Args:
            destination_config (omegaconf.dictconfig.DictConfig): configuration for the destination
        """
        self.config = destination_config.config
        self.name = destination_config.name
        self.bucket = self.config.bucket
        self.format = self.config.format
        self.data_stage = "raw"

    @property
    @abc.abstractmethod
    def prefix(self):
        pass

    def get_object_path(self, source_name, source_table_name: str) -> str:
        """Get full object path

        Args:
            source_name (str): name of the source
            source_table_name (str): name of the source table

        Returns:
            str: Full object path
        """
        timestamp = datetime.datetime.now().strftime("%m_%d_%Y_%H_%M_%S")
        path = f"{self.prefix}/{self.bucket}/{source_name}/{source_table_name}/{source_table_name}_{timestamp}.{self.format}"
        return path

    def _prepare_path(self, path: str) -> None:
        """Hook for subclasses (e.g. create local parent directories)."""

    def load(
        self,
        source_name: str,
        source_table_name: str,
        data: duckdb.DuckDBPyRelation,
        con: duckdb.DuckDBPyConnection,
    ):
        """Write the relation to object storage with DuckDB COPY

        Args:
            source_name (str): name of the source
            source_table_name (str): name of the source table
            data (duckdb.DuckDBPyRelation): data to load
            con (duckdb.DuckDBPyConnection): run connection

        Raises:
            ObjectStorageDestinationError: if any exception is raised during load to destination
        """
        file_path = self.get_object_path(source_name, source_table_name)
        view_name = "_hermes_out"
        try:
            if self.format not in COPY_OPTIONS:
                raise ValueError(
                    f"Unsupported format '{self.format}', expected one of {sorted(COPY_OPTIONS)}"
                )
            self._prepare_path(file_path)
            data.create_view(view_name, replace=True)
            escaped = file_path.replace("'", "''")
            con.execute(f"COPY {view_name} TO '{escaped}' {COPY_OPTIONS[self.format]}")
        except Exception as e:
            raise ObjectStorageDestinationError(
                name=self.name, path=file_path, error=str(e)
            )
        finally:
            try:
                con.execute(f"DROP VIEW IF EXISTS {view_name}")
            except Exception:
                pass
