from unittest.mock import patch

import pytest
from s3_destination.connector import S3Destination

import hermes

TEST_PIPELINE_NAME = "sync_float_rates"


@pytest.fixture
def set_config_for_object_storage(monkeypatch, test_folder):
    monkeypatch.setenv(
        "HERMES_ARTIFACTS_FOLDER",
        f"{test_folder}/assets/artifacts/object_storage",
    )
    yield


def test_object_storage(
    set_config_for_object_storage,
    set_aws_env_vars,
    mock_custom_source_extract,
    local_duckdb_connection,
    get_dirham_change_rates_data,
    set_hermes_project_folder,
    tmp_path,
):
    """Full run: custom source -> DuckDB relation -> COPY (redirected to a local path)."""
    target = tmp_path / "out" / "rates.json"
    with patch.object(S3Destination, "get_object_path", return_value=target.as_posix()), \
         patch.object(S3Destination, "_prepare_path", lambda self, p: target.parent.mkdir(parents=True, exist_ok=True)):
        pipeline_run = hermes.get_pipeline(TEST_PIPELINE_NAME).create_run()
        pipeline_run.run()

    assert pipeline_run.successes == [
        {
            "source_name": "float_rates",
            "source_table_name": "dirham_change_rates",
            "destination_name": "landing_zone",
        }
    ]
    import duckdb

    rows = duckdb.sql(f"SELECT * FROM read_json_auto('{target.as_posix()}')").fetchall()
    assert len(rows) == len(get_dirham_change_rates_data)


def test_object_storage_exception(
    set_config_for_object_storage,
    set_aws_env_vars,
    mock_custom_source_extract,
    local_duckdb_connection,
    set_hermes_project_folder,
    run_context_timestamps,
    tmp_path,
):
    blocker = tmp_path / "file"
    blocker.write_text("x")  # a file where a directory is needed -> COPY fails
    bad_path = (blocker / "rates.json").as_posix()
    with patch.object(S3Destination, "get_object_path", return_value=bad_path):
        pipeline_run = hermes.get_pipeline(TEST_PIPELINE_NAME).create_run(
            run_context=run_context_timestamps
        )
        pipeline_run.run()

    assert pipeline_run.successes == []
    error = pipeline_run.errors[0]
    assert error["source_name"] == "float_rates"
    assert error["source_table_name"] == "dirham_change_rates"
    assert error["destination_name"] == "landing_zone"
    assert error["error_type"] == "ObjectStorageDestinationError"
