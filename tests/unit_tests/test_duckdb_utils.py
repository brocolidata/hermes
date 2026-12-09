from unittest.mock import MagicMock, patch

import pandas as pd
import pyarrow as pa
import pytest

from hermes import duckdb_utils, settings

CFG = {"memory_limit": "1GB", "threads": 2, "temp_directory": None,
       "extensions": [], "credential_chain": True}


def test_create_connection_applies_settings():
    con = duckdb_utils.create_connection(CFG)
    assert con.execute("SELECT current_setting('threads')").fetchone()[0] == 2
    con.close()


def test_create_connection_loads_extensions_and_secret():
    fake = MagicMock()
    with patch("hermes.duckdb_utils.duckdb.connect", return_value=fake):
        duckdb_utils.create_connection(CFG, extensions=("httpfs", "aws"))
    sqls = [c.args[0] for c in fake.execute.call_args_list]
    assert "INSTALL httpfs" in sqls and "LOAD aws" in sqls
    assert any("PROVIDER credential_chain" in s for s in sqls)


def test_create_connection_no_extensions_no_secret():
    fake = MagicMock()
    with patch("hermes.duckdb_utils.duckdb.connect", return_value=fake):
        duckdb_utils.create_connection(CFG)
    sqls = [c.args[0] for c in fake.execute.call_args_list]
    assert not any("SECRET" in s or "INSTALL" in s for s in sqls)


def test_create_connection_temp_directory(tmp_path):
    fake = MagicMock()
    with patch("hermes.duckdb_utils.duckdb.connect", return_value=fake):
        duckdb_utils.create_connection(CFG | {"temp_directory": str(tmp_path)})
    assert f"SET temp_directory='{tmp_path}'" in [c.args[0] for c in fake.execute.call_args_list]


@pytest.mark.parametrize(
    "obj",
    [[{"a": 1}], pd.DataFrame([{"a": 1}]), pa.Table.from_pylist([{"a": 1}])],
)
def test_as_relation(duckdb_con, obj):
    assert duckdb_utils.as_relation(duckdb_con, obj).fetchall() == [(1,)]


def test_as_relation_passthrough(duckdb_con, sample_relation):
    assert duckdb_utils.as_relation(duckdb_con, sample_relation) is sample_relation


def test_as_relation_rejects_other(duckdb_con):
    with pytest.raises(TypeError):
        duckdb_utils.as_relation(duckdb_con, {"a": 1})


def test_get_duckdb_config_precedence(monkeypatch, tmp_path):
    monkeypatch.setenv("HERMES_PROJECT_PATH", str(tmp_path))
    assert settings.get_duckdb_config()["memory_limit"] == settings.DUCKDB_DEFAULTS["memory_limit"]
    (tmp_path / "hermes_config.yml").write_text("duckdb:\n  memory_limit: 3GB\n  threads: 8\n")
    cfg = settings.get_duckdb_config()
    assert (cfg["memory_limit"], cfg["threads"]) == ("3GB", 8)
    monkeypatch.setenv("HERMES_DUCKDB_THREADS", "1")
    monkeypatch.setenv("HERMES_DUCKDB_TEMP_DIRECTORY", str(tmp_path / "tmp"))
    cfg = settings.get_duckdb_config()
    assert cfg["threads"] == 1 and cfg["memory_limit"] == "3GB"
    assert (tmp_path / "tmp").is_dir()
