from unittest.mock import MagicMock

import pytest
from athena_iceberg_destination.connector import AthenaIcebergDestination
from athena_iceberg_destination.exceptions import AthenaIcebergDestinationError
from omegaconf import DictConfig


@pytest.fixture
def test_destination_config():
    """Fixture to create a test destination config."""
    return DictConfig(
        {
            "name": "demo_athena_iceberg",
            "config": {
                "glue_database": "raw_glue_database",
                "table_location": "s3://a-bucket/table-location",
                "temp_path": "s3://a-bucket/temp-path",
                "account_id": "123456789012",
            },
        }
    )


def _mock_con(attached: int, table_exists: int):
    con = MagicMock()
    con.execute.return_value.fetchone.side_effect = [(attached,), (table_exists,)]
    return con


def _sqls(con):
    return [c.args[0] for c in con.execute.call_args_list]


def test_extensions():
    assert AthenaIcebergDestination.extensions == ("httpfs", "aws", "iceberg")


def test_load_creates_table(test_destination_config):
    destination = AthenaIcebergDestination(test_destination_config)
    assert destination.name == "demo_athena_iceberg"
    con = _mock_con(attached=0, table_exists=0)
    relation = MagicMock()

    destination.load("test_source", "test_table", relation, con)

    sqls = _sqls(con)
    assert any("ATTACH '123456789012' AS hermes_glue (TYPE iceberg, ENDPOINT_TYPE glue)" in s for s in sqls)
    assert any(
        s.startswith("CREATE TABLE hermes_glue.raw_glue_database.test_table AS SELECT * FROM _hermes_in")
        for s in sqls
    )
    relation.create_view.assert_called_once()


def test_load_appends_when_table_exists(test_destination_config):
    destination = AthenaIcebergDestination(test_destination_config)
    con = _mock_con(attached=1, table_exists=1)
    destination.load("test_source", "test_table", MagicMock(), con)

    sqls = _sqls(con)
    assert not any(s.startswith("ATTACH") for s in sqls)
    assert any(s.startswith("INSERT INTO hermes_glue.raw_glue_database.test_table") for s in sqls)


def test_load_data_exception(test_destination_config):
    destination = AthenaIcebergDestination(test_destination_config)
    con = MagicMock()
    con.execute.side_effect = Exception("catalog error")
    with pytest.raises(AthenaIcebergDestinationError):
        destination.load("test_source", "test_table", MagicMock(), con)
