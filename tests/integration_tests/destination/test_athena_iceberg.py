import pytest

import hermes

TEST_PIPELINE_NAME = "sync_float_rates"
SOURCE_TABLE_NAME = "dirham_change_rates"


@pytest.fixture
def set_config_for_athena_iceberg(monkeypatch, test_folder):
    monkeypatch.setenv(
        "HERMES_ARTIFACTS_FOLDER", f"{test_folder}/assets/artifacts/athena_iceberg"
    )
    yield


def _sqls(con):
    return [c.args[0] for c in con.execute.call_args_list]


def test_athena_iceberg(
    set_config_for_athena_iceberg,
    set_aws_env_vars,
    mock_duckdb_connection,
    mock_custom_source_extract,
    set_hermes_project_folder,
):
    """The Iceberg destination attaches the Glue catalog and creates the table via DuckDB SQL.

    Real Glue/Iceberg writes aren't covered here (moto has no support for them).
    """
    pipeline_run = hermes.get_pipeline(TEST_PIPELINE_NAME).create_run()
    pipeline_run.run()

    assert pipeline_run.successes == [
        {
            "source_name": "float_rates",
            "source_table_name": "dirham_change_rates",
            "destination_name": "demo_athena_iceberg",
        }
    ]
    sqls = _sqls(mock_duckdb_connection)
    assert any(s.startswith("ATTACH") and "ENDPOINT_TYPE glue" in s for s in sqls)
    assert any(
        s.startswith(f"CREATE TABLE hermes_glue.raw_glue_database.{SOURCE_TABLE_NAME}")
        for s in sqls
    )


def test_athena_iceberg_exception(
    set_config_for_athena_iceberg,
    set_aws_env_vars,
    mock_duckdb_connection,
    mock_custom_source_extract,
    set_hermes_project_folder,
    run_context_timestamps,
):
    mock_duckdb_connection.execute.side_effect = Exception("catalog error")
    pipeline_run = hermes.get_pipeline(TEST_PIPELINE_NAME).create_run(
        run_context=run_context_timestamps
    )
    pipeline_run.run()

    assert pipeline_run.successes == []
    error = pipeline_run.errors[0]
    assert error["error_type"] == "AthenaIcebergDestinationError"
    assert "catalog error" in error["error_message"]
    assert error["run_context"] == run_context_timestamps
