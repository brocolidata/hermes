import os
import pathlib
import omegaconf
import pytest

import hermes


def get_test_pipelines():
    config_folder = os.getenv("HERMES_CONFIG_FOLDER")
    CONFIG_FILE = "test_pipelines.yml"
    config_file_path = pathlib.Path(config_folder, CONFIG_FILE)
    config = omegaconf.OmegaConf.load(config_file_path)
    pipeline_names = [p.name for p in config.pipelines]
    return pipeline_names


@pytest.fixture
def set_aws_env_vars(monkeypatch):
    """Fixture to set environment variables for tests."""
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test-access-key")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test-secret-key")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-3")

    yield  # Provide the environment setup to tests


@pytest.fixture
def patch_config(monkeypatch, test_folder):
    """Fixture to set environment variables for tests."""

    monkeypatch.setenv("HERMES_ARTIFACTS_FOLDER", f"{test_folder}/assets/artifacts")
    yield


@pytest.mark.parametrize("pipeline_name", ["sync_float_rates"])
def test_multi_destination_pipelines(
    patch_config,
    set_aws_env_vars,
    mock_duckdb_connection,
    set_hermes_project_folder,
    pipeline_name,
):
    hermes.run_pipeline(pipeline_name)
    sqls = [c.args[0] for c in mock_duckdb_connection.execute.call_args_list]
    assert any(s.startswith("COPY") for s in sqls)
    assert any(s.startswith("CREATE TABLE") or s.startswith("INSERT INTO") for s in sqls)
