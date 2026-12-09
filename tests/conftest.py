import datetime as dt
import json
import pathlib
from unittest.mock import MagicMock, patch

import duckdb
import omegaconf
import pandas as pd
import pyarrow as pa
import pytest
from custom_source.connector import CustomSource


@pytest.fixture
def set_aws_env_vars(monkeypatch):
    """Fixture to set environment variables for tests."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test-access-key")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test-secret-key")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-3")

    yield  # Provide the environment setup to tests


@pytest.fixture
def set_hermes_project_folder(monkeypatch):
    """Fixture to set environment variables for tests."""
    current_dir = pathlib.Path(__file__).parent.as_posix()

    monkeypatch.setenv(
        # "HERMES_CONFIG_FOLDER", "tests/assets/config/test_athena_iceberg"
        "HERMES_PROJECT_PATH",
        f"{current_dir}/assets/test_project",
    )
    yield  # Provide the environment setup to tests


@pytest.fixture
def set_hermes_config_folder(monkeypatch):
    """Fixture to set environment variables for tests."""
    current_dir = pathlib.Path(__file__).parent.as_posix()

    monkeypatch.setenv(
        # "HERMES_CONFIG_FOLDER", "tests/assets/config/test_athena_iceberg"
        "HERMES_CONFIG_FOLDER",
        f"{current_dir}/tests/assets/config/",
    )
    yield  # Provide the environment setup to tests


@pytest.fixture
def duckdb_con():
    """Fixture providing an in-memory DuckDB connection."""
    con = duckdb.connect(":memory:")
    yield con
    con.close()


@pytest.fixture
def sample_relation(duckdb_con):
    """Fixture providing a small DuckDB relation."""
    return duckdb_con.from_arrow(
        pa.Table.from_pylist([{"id": 1, "value": "A"}, {"id": 2, "value": "B"}])
    )


## CUSTOM SOURCE FIXTURES

DIRHAM_CHANGE_RATES_TEST_DATA = pathlib.Path(
    pathlib.Path(__file__).resolve().parent,
    "assets",
    "data",
    "dirham_change_rates.json",
)


@pytest.fixture
def get_dirham_change_rates_data():
    with open(DIRHAM_CHANGE_RATES_TEST_DATA, "r") as f:
        json_data = json.load(f)
    return json_data


@pytest.fixture
def mock_custom_source_extract(get_dirham_change_rates_data):
    """Fixture to patch CustomSource.extract and return JSON content as DataFrame."""

    with patch.object(
        CustomSource,
        "extract",
        return_value={"float_rates": get_dirham_change_rates_data},
    ) as mock_extract:
        yield mock_extract  # Provide the mock to tests


@pytest.fixture
def get_processed_float_rates_test_data(get_dirham_change_rates_data):
    df = pd.DataFrame(list(get_dirham_change_rates_data.values()))
    return df


@pytest.fixture
def demo_config():
    TEST_CONFIG_PATH = pathlib.Path(
        pathlib.Path(__file__).resolve().parent,
        "assets",
        "config",
        "test_pipelines.yml",
    )
    config = omegaconf.OmegaConf.load(TEST_CONFIG_PATH)
    return config


@pytest.fixture
def test_folder():
    current_dir = pathlib.Path(__file__).parent.as_posix()
    return current_dir

@pytest.fixture
def run_context_timestamps():
    now = dt.datetime.now()
    tomorrow = now + dt.timedelta(days=1)
    return {
        "start_timestamp": now.timestamp(),
        "end_timestamp": tomorrow.timestamp()
    }

## DUCKDB RUN CONNECTION FIXTURES

@pytest.fixture
def mock_duckdb_connection():
    """Patch the per-run connection factory with a MagicMock connection (no AWS/extension calls)."""
    con = MagicMock()
    con.execute.return_value.fetchone.return_value = (0,)
    with patch("hermes.pipeline.duckdb_utils.create_connection", return_value=con):
        yield con


@pytest.fixture
def local_duckdb_connection():
    """Patch the per-run connection factory with a real in-memory connection without extensions."""
    with patch(
        "hermes.pipeline.duckdb_utils.create_connection",
        side_effect=lambda *a, **k: duckdb.connect(":memory:"),
    ) as factory:
        yield factory


@pytest.fixture(autouse=True)
def clear_definitions_cache():
    """get_definitions_from_file is lru_cached; isolate tests that use different artifact folders."""
    from hermes.utils import get_definitions_from_file

    get_definitions_from_file.cache_clear()
    yield
    get_definitions_from_file.cache_clear()
