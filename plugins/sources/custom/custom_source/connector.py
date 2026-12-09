import abc
import pathlib
import typing
from runpy import run_path

import omegaconf
from custom_source.exceptions import CustomSourceError

from hermes import settings
from hermes.sources.utils import BaseSource


class CustomSource(BaseSource):
    """Custom source connector."""

    def __init__(self, source_config: omegaconf.dictconfig.DictConfig):
        """Create an instance of the connector

        Args:
            source_config (omegaconf.dictconfig.DictConfig): configuration for the source
        """
        self.name = source_config.name
        self.description = source_config.description
        self.config = source_config.config
        self.output_tables = source_config.config.tables
        self.extractor_name = self.config.extractor
        self.module_file_path = self.config.module_path
        self.extractor_obj = self._get_extractor()

    def _get_table_config(
        self, source_table_name: str
    ) -> omegaconf.dictconfig.DictConfig:
        """Get table configuration from output tables

        Args:
            source_table_name (str): name of the source table

        Raises:
            CustomSourceError: if the table configuration cannot be found

        Returns:
            omegaconf.dictconfig.DictConfig: table configuration
        """
        try:
            table_config = list(
                filter(lambda t: t.name == source_table_name, self.output_tables)
            )[0]
        except IndexError:
            raise CustomSourceError(
                name=self.name,
                process_step="extraction",
                error=f"{source_table_name} table configuration cannot be found in {self.name} output tables",
            )
        return table_config

    def _get_extractor(self) -> typing.Callable:
        """Get entrypoint function for the source connector

        Raises:
            CustomSourceError: if the extractor or its module cannot be found

        Returns:
            typing.Callable: source connector entrypoint function
        """
        custom_connectors_path = settings.get_custom_connectors_folder()["path"]
        module_path = pathlib.Path(custom_connectors_path, self.module_file_path)
        try:
            module_obj = run_path(module_path)
            extractor_obj = module_obj.get(self.extractor_name)
        except FileNotFoundError:
            raise CustomSourceError(
                name=self.name,
                process_step="initialization",
                error=f"{self.extractor_name} function cannot be found in {module_path.as_posix()}",
            )
        if not extractor_obj:
            raise CustomSourceError(
                name=self.name,
                process_step="initialization",
                error=f"{self.extractor_name} function cannot be found in {module_path.as_posix()}",
            )
        return extractor_obj


    def extract(
        self, source_table_name: str, run_context: dict, con=None
    ) -> dict[str, typing.Any]:
        """Run the extract method of the custom extractor

        Args:
            source_table_name (str): name of the source table
            run_contect (dict): context of the pipeline run

        Raises:
            CustomSourceError: if any exception is raised during the call to the extract method

        Returns:
            dict[str, typing.Any]: outputs of the extract method, mapping of source table name to raw data
        """
        table_config = self._get_table_config(source_table_name)
        kwargs = omegaconf.OmegaConf.to_container(table_config.kwargs) | {"run_context":run_context}
        try:
            extractor = self.extractor_obj()
            dc_outputs = extractor.extract(**kwargs)
        except Exception as e:
            raise CustomSourceError(
                name=self.name, process_step="extracting", error=str(e)
            )
        return dc_outputs

    def to_tabular(self, raw_data: typing.Any, source_table_name: str) -> typing.Any:
        """Call the user-defined to_tabular method of the custom extractor

        Args:
            raw_data (typing.Any): raw output of the extract method for the table
            source_table_name (str): name of the source table

        Raises:
            CustomSourceError: if the extractor doesn't define to_tabular or it fails

        Returns:
            typing.Any: Relation, Arrow table, DataFrame or list of dicts
        """
        try:
            extractor = self.extractor_obj()
            tabular = extractor.to_tabular(raw_data)
        except Exception as e:
            raise CustomSourceError(
                name=self.name, process_step="tabularization", error=str(e)
            )
        if tabular is NotImplemented:
            raise CustomSourceError(
                name=self.name,
                process_step="tabularization",
                error=f"{self.extractor_name} must implement to_tabular()",
            )
        return tabular

    def process_data(self, dc_outputs: dict[str, typing.Any]) -> typing.Any:
        """Run the process_data method of the custom extractor

        Args:
            dc_outputs (dict[str, typing.Any]): outputs of the extract method, mapping of source table name to raw data

        Raises:
            CustomSourceError: if any exception is raised during the call to the process_data method

        Returns:
            typing.Any: processed tabular data (Relation, Arrow table, DataFrame or list of dicts)
        """
        try:
            extractor = self.extractor_obj()
            processed_data = extractor.process_data(dc_outputs)
        except Exception as e:
            raise CustomSourceError(
                name=self.name, process_step="data processing", error=str(e)
            )
        return processed_data


class CustomSourceExtractor(abc.ABC):
    @abc.abstractmethod
    def extract():
        return NotImplemented

    @abc.abstractmethod
    def to_tabular(self, raw_data: typing.Any) -> typing.Any:
        """Convert the raw output of one table to a Relation, Arrow table, DataFrame or list of dicts."""
        return NotImplemented

    def process_data(self, raw_data: dict) -> typing.Any:
        """Optional: processed-stage transformation returning tabular data."""
        return NotImplemented
