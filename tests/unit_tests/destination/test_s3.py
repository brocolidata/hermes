from unittest.mock import MagicMock

import omegaconf
import pytest

# from hermes.exceptions import ObjectStorageDestinationError
from generic_object_storage_destination.exceptions import ObjectStorageDestinationError

# from hermes.destinations.object_storage import ObjectStorageDestination
from s3_destination.connector import S3Destination

from hermes import settings

# TEST_PIPELINE_NAME = "sync_float_rates"
BUCKET_NAME = "a-bucket"
SOURCE_NAME = "float_rates"
TEST_SERVICE_PREFIX = settings.ObjectStorageServicesPrefixes.s3.value
SOURCE_TABLE_NAME = "dirham_change_rates"


@pytest.fixture
def mock_object_storage_config():
    """Fixture to provide a mock object storage configuration."""
    config_dict = {
        "name": "landing_zone",
        "config": {
            "bucket": BUCKET_NAME,
            "format": "json",
            "service": "s3",
        },
    }
    return omegaconf.OmegaConf.create(config_dict)


def test_object_storage_destination_init(mock_object_storage_config):
    """Test the initialization of ObjectStorageDestination."""
    destination = S3Destination(mock_object_storage_config)
    assert destination.name == "landing_zone"
    assert destination.bucket == BUCKET_NAME
    assert destination.prefix == TEST_SERVICE_PREFIX
    assert destination.format == "json"
    assert destination.data_stage == "raw"


def test_get_prefix(mock_object_storage_config):
    """Test the _get_prefix method."""
    destination = S3Destination(mock_object_storage_config)
    assert destination.prefix == TEST_SERVICE_PREFIX


def test_get_object_path(mock_object_storage_config):
    """Test the get_object_path method."""
    destination = S3Destination(mock_object_storage_config)
    path = destination.get_object_path(SOURCE_NAME, SOURCE_TABLE_NAME)
    expected_path_start = f"{TEST_SERVICE_PREFIX}/{BUCKET_NAME}/{SOURCE_NAME}/{SOURCE_TABLE_NAME}/{SOURCE_TABLE_NAME}_"
    assert path.startswith(expected_path_start)


def test_extensions():
    assert S3Destination.extensions == ("httpfs", "aws")


def test_load_issues_copy(mock_object_storage_config, sample_relation):
    """load() must COPY the relation to the s3 path."""
    destination = S3Destination(mock_object_storage_config)
    con = MagicMock()
    relation = MagicMock()
    destination.load(SOURCE_NAME, SOURCE_TABLE_NAME, relation, con)

    relation.create_view.assert_called_once()
    copy_sql = con.execute.call_args_list[0].args[0]
    assert copy_sql.startswith("COPY _hermes_out TO 's3://")
    assert "FORMAT json" in copy_sql


def test_load_unsupported_format(mock_object_storage_config, sample_relation, duckdb_con):
    mock_object_storage_config.config.format = "xml"
    destination = S3Destination(mock_object_storage_config)
    with pytest.raises(ObjectStorageDestinationError):
        destination.load("test_source", "test_table", sample_relation, duckdb_con)


def test_load_copy_exception(mock_object_storage_config):
    destination = S3Destination(mock_object_storage_config)
    con = MagicMock()
    con.execute.side_effect = Exception("COPY failed")
    with pytest.raises(ObjectStorageDestinationError):
        destination.load("test_source", "test_table", MagicMock(), con)
