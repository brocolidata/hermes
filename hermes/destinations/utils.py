import abc

import duckdb


class BaseDestination(abc.ABC):
    #: DuckDB extensions this destination needs on the run connection
    extensions: tuple[str, ...] = ()

    @abc.abstractmethod
    def load(
        self,
        source_name: str,
        source_table_name: str,
        data: duckdb.DuckDBPyRelation,
        con: duckdb.DuckDBPyConnection,
    ):
        return NotImplemented
