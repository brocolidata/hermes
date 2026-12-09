import duckdb
import pyarrow as pa

from hermes import settings


def create_connection(
    config: dict | None = None, extensions: tuple[str, ...] | list[str] = ()
) -> duckdb.DuckDBPyConnection:
    """Create a per-run in-memory DuckDB connection.

    Args:
        config: DuckDB settings (defaults to settings.get_duckdb_config()).
        extensions: extra extensions required by the run's connectors
            (e.g. httpfs, aws, iceberg), added to those in config.
    """
    cfg = config if config is not None else settings.get_duckdb_config()
    con = duckdb.connect(":memory:")
    con.execute(f"SET memory_limit='{cfg['memory_limit']}'")
    con.execute(f"SET threads={int(cfg['threads'])}")
    if cfg.get("temp_directory"):
        con.execute(f"SET temp_directory='{cfg['temp_directory']}'")
    exts = list(dict.fromkeys([*cfg.get("extensions", []), *extensions]))
    for ext in exts:
        con.execute(f"INSTALL {ext}")
        con.execute(f"LOAD {ext}")
    if cfg.get("credential_chain") and ({"httpfs", "aws"} & set(exts)):
        con.execute("CREATE OR REPLACE SECRET hermes_aws (TYPE s3, PROVIDER credential_chain)")
    return con


def as_relation(con: duckdb.DuckDBPyConnection, obj) -> duckdb.DuckDBPyRelation:
    """Normalize a tabular object into a DuckDB Relation bound to `con`."""
    if isinstance(obj, duckdb.DuckDBPyRelation):
        return obj
    if isinstance(obj, (pa.Table, pa.RecordBatch)):
        return con.from_arrow(obj)
    if isinstance(obj, list) and all(isinstance(r, dict) for r in obj):
        return con.from_arrow(pa.Table.from_pylist(obj))
    if type(obj).__module__.split(".")[0] in ("pandas", "polars"):
        return con.from_df(obj) if type(obj).__module__.startswith("pandas") else con.from_arrow(obj.to_arrow())
    raise TypeError(
        f"Cannot convert {type(obj).__name__} to a DuckDB relation; "
        "return a Relation, Arrow table, DataFrame or list of dicts"
    )
