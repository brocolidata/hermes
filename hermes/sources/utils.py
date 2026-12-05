import abc
from typing import Any

import duckdb

from hermes.duckdb_utils import as_relation


class BaseSource(abc.ABC):
    @abc.abstractmethod
    def extract(self, source_table_name: str, run_context: dict, con: duckdb.DuckDBPyConnection):
        return NotImplemented

    @abc.abstractmethod
    def _get_table_config(self, source_table_name: str) -> dict:
        """Look up table configuration for the given source table name.

        Returns a dict-like object containing table configuration (e.g. data_key).
        Subclasses must implement this to provide per-table metadata.
        """
        return NotImplemented

    @abc.abstractmethod
    def to_tabular(self, raw_data: Any, source_table_name: str) -> Any:
        """Convert the raw extract output of one table to something tabular:
        a DuckDB Relation, Arrow table, DataFrame or list of dicts."""
        return NotImplemented

    def to_relation(
        self, con: duckdb.DuckDBPyConnection, data: Any, source_table_name: str
    ) -> duckdb.DuckDBPyRelation:
        """Convert raw extract output to a Relation via to_tabular()."""
        return as_relation(con, self.to_tabular(data, source_table_name))
