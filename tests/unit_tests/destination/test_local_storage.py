import omegaconf
import pytest
from generic_object_storage_destination.exceptions import ObjectStorageDestinationError
from local_storage_destination.connector import LocalStorageDestination

BUCKET_NAME = "a-local-bucket"
SOURCE_NAME = "local_files"
TEST_SERVICE_PREFIX = ""
SOURCE_TABLE_NAME = "my_documents"


@pytest.fixture
def mock_local_storage_config():
    """Fixture to provide a mock local storage configuration."""
    config_dict = {
        "name": "local_landing_zone",
        "config": {
            "bucket": BUCKET_NAME,
            "format": "json",
            "service": "local_storage",
        },
    }
    return omegaconf.OmegaConf.create(config_dict)


def test_local_storage_destination_init(mock_local_storage_config):
    """Test the initialization of LocalStorageDestination."""
    destination = LocalStorageDestination(mock_local_storage_config)
    assert destination.name == "local_landing_zone"
    assert destination.bucket == BUCKET_NAME
    assert destination.prefix == TEST_SERVICE_PREFIX
    assert destination.format == "json"
    assert destination.data_stage == "raw"


def test_get_prefix(mock_local_storage_config):
    """Test the _get_prefix method."""
    destination = LocalStorageDestination(mock_local_storage_config)
    assert destination.prefix == TEST_SERVICE_PREFIX


def test_get_object_path(mock_local_storage_config):
    """Test the get_object_path method."""
    destination = LocalStorageDestination(mock_local_storage_config)
    path = destination.get_object_path(SOURCE_NAME, SOURCE_TABLE_NAME)
    expected_path_start = f"{TEST_SERVICE_PREFIX}/{BUCKET_NAME}/{SOURCE_NAME}/{SOURCE_TABLE_NAME}/{SOURCE_TABLE_NAME}_"
    assert path.startswith(expected_path_start)


@pytest.mark.parametrize("fmt", ["json", "csv", "parquet"])
def test_load_writes_file(
    mock_local_storage_config, sample_relation, duckdb_con, tmp_path, fmt
):
    """load() writes a readable file in each supported format."""
    mock_local_storage_config.config.bucket = (tmp_path / "bucket").as_posix()
    mock_local_storage_config.config.format = fmt
    destination = LocalStorageDestination(mock_local_storage_config)
    destination.load(SOURCE_NAME, SOURCE_TABLE_NAME, sample_relation, duckdb_con)

    files = list((tmp_path / "bucket" / SOURCE_NAME / SOURCE_TABLE_NAME).glob(f"*.{fmt}"))
    assert len(files) == 1
    reader = {"json": "read_json_auto", "csv": "read_csv_auto", "parquet": "read_parquet"}[fmt]
    rows = duckdb_con.sql(
        f"SELECT id, value FROM {reader}('{files[0].as_posix()}') ORDER BY id"
    ).fetchall()
    assert rows == [(1, "A"), (2, "B")]


def test_load_unsupported_format(mock_local_storage_config, sample_relation, duckdb_con):
    mock_local_storage_config.config.format = "xml"
    destination = LocalStorageDestination(mock_local_storage_config)
    with pytest.raises(ObjectStorageDestinationError):
        destination.load("test_source", "test_table", sample_relation, duckdb_con)
