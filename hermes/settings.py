import enum
import os
import pathlib
from pathlib import Path

import yaml

from hermes.exceptions import ConfigLoadError

HERMES_DEFINITIONS_FILE = "definitions.json"
HERMES_CONFIG_FILE = "hermes_config.yml"


class ConnectorsMetaTypes(str, enum.Enum):
    source = "source"
    destination = "destination"


class ObjectStorageServicesPrefixes(str, enum.Enum):
    gcs = "gs:/"
    s3 = "s3:/"


class NodeTypes(str, enum.Enum):
    sources = "sources"
    destinations = "destinations"
    pipelines = "pipelines"


def get_hermes_project_folder_from_env_var():
    return os.getenv('HERMES_PROJECT_PATH')

def load_hermes_config_file():
    """Load the configuration file for the Hermes CLI"""
    config_file = get_hermes_config_file_path()
    with open(config_file, "r") as f:
        return yaml.safe_load(f) or {}


def resolve_path_from_env_config(
    env_var_name: str,
    config_key: str,
    path_description: str,
    create_if_missing: bool = False,
) -> dict:
    """
    Generic helper function to resolve a path from an environment variable or configuration file.
    Args:
        env_var_name (str): The name of the environment variable to check.
        config_key (str): The key in the configuration file to check if the environment variable is not set.
        path_description (str): A description of the path for error messages.
        create_if_missing (bool): If True, create the directory if it does not exist.
    Returns:
        dict: A dictionary containing the resolved path and the source of the path (environment variable or configuration file).
    Raises:
        ConfigLoadError: If the path cannot be resolved from either the environment variable or the configuration file.
    Example:
        example_path = {
        "path": "C:/Users/Anass/Desktop/marimo_lab/hermes_config.yml",
        "source": "environment_variable",
        }
    """
    path_dict = {}

    #! 1. Try environment variable first (highest priority)
    env_path = os.getenv(env_var_name)
    if env_path:
        path = pathlib.Path(env_path)
        path_dict["path"] = path
        path_dict["source"] = "environment_variable"
    else:
        #! 2. Try config file
        try:
            config = load_hermes_config_file()
            if not config:
                raise ConfigLoadError(
                    process_step=f"load {path_description}",
                    error=f"{HERMES_CONFIG_FILE} file is empty or not found",
                )
            config_paths = config.get("project_paths", {})
            config_path = config_paths.get(config_key)
            if not config_path:
                raise ConfigLoadError(
                    process_step=f"access to {path_description}",
                    error=f"{env_var_name} environment variable or '{config_key}' entry in {HERMES_CONFIG_FILE} must be set",
                )
            path = pathlib.Path(config_path)
            path_dict["path"] = path
            path_dict["source"] = "configuration_file"
        except FileNotFoundError as e:
            raise ConfigLoadError(
                process_step=f"Load config from   {path_description}",
                error=f"Failed to load config file {HERMES_CONFIG_FILE}: {str(e)}",
            )
    #! 3. Resolve relative or absolute path

    path = path_dict["path"]
    if not path.is_absolute():
        project_root = get_hermes_project_folder_from_env_var()
        path = pathlib.Path(project_root, path)

    path = path.resolve()

    if not path.exists():
        if create_if_missing:
            try:
                path.mkdir(parents=True, exist_ok=True)
                print(f"Created {path_description} directory: {path}")
            except Exception as e:
                raise ConfigLoadError(
                    process_step=f"create {path_description}",
                    error=f"Failed to create directory '{path}': {str(e)}",
                )
        else:
            raise ConfigLoadError(
                process_step=f"access {path_description}",
                error=f"{path_description.title()} path '{path}' does not exist",
            )
    if not path.is_dir():
        raise ConfigLoadError(
            process_step=f"validate {path_description}",
            error=f"{path_description.title()} path '{path}' exists but is not a directory",
        )
    path_dict["path"] = pathlib.Path(path)
    return path_dict


def get_hermes_config_file_path() -> pathlib.Path | None:
    """Get the full path of hermes_config.yml configuration file"""
    project_root = get_hermes_project_folder_from_env_var()
    config_file = pathlib.Path(project_root, HERMES_CONFIG_FILE)
    if not config_file.exists():
        return None
    return config_file


def get_config_folder(create_if_missing: bool = False):
    """Get the value of HERMES_CONFIG_FOLDER environment variable

    Raises:
        ConfigLoadError: if HERMES_CONFIG_FOLDER environment variable isn't set

    Returns:
       dict: A dictionary containing the resolved path and the source of the path (environment variable or configuration file)

    Example :
        config_path = {
            "path": "C:/Users/Desktop/hermes_lab/hermes_config",
            "source": "environment_variable or configuration_file",
        }
    """
    config_dict = resolve_path_from_env_config(
        env_var_name="HERMES_CONFIG_FOLDER",
        config_key="configuration_folder",
        path_description="Hermes configuration folder",
        create_if_missing=create_if_missing,
    )
    return config_dict


def get_artifacts_folder(create_if_missing: bool = False):
    """Get the value of HERMES_ARTIFACTS_FOLDER environment variable

    Raises:
        ConfigLoadError: if HERMES_ARTIFACTS_FOLDER environment variable isn't set

    Returns:
       dict: A dictionary containing the resolved path and the source of the path (environment variable or configuration file)
    Example :
        artefacts_path = {
            "path": "C:/Users/Desktop/hermes_lab/hermes_artifacts",
            "source": "environment_variable or configuration_file",
        }
    """
    artefacts_dict = resolve_path_from_env_config(
        env_var_name="HERMES_ARTIFACTS_FOLDER",
        config_key="artifacts_folder",
        path_description="artifacts folder",
        create_if_missing=create_if_missing,
    )
    return artefacts_dict


def get_custom_connectors_folder(create_if_missing: bool = False):
    """Get the value of HERMES_CUSTOM_CONNECTORS_FOLDER environment variable

    Raises:
        ConfigLoadError: HERMES_CUSTOM_CONNECTORS_FOLDER environment variable isn't set

    Returns:
       dict: A dictionary containing the resolved path and the source of the path (environment variable or configuration file)
    Example :
        custom_connectors_path = {
            "path": "C:/Users/Desktop/hermes_lab/hermes_custom_connectors",
            "source": "environment_variable or configuration_file",
        }
    """
    custom_connectors_dict = resolve_path_from_env_config(
        env_var_name="HERMES_CUSTOM_CONNECTORS_FOLDER",
        config_key="custom_connectors_folder",
        path_description="custom connectors folder",
        create_if_missing=create_if_missing,
    )
    return custom_connectors_dict


def get_definition_file_path() -> pathlib.Path:
    """Get the full path of Hermes definition file

    Returns:
        pathlib.Path: Full path of Hermes definition file
    """
    artifacts_result = get_artifacts_folder()
    artifact_folder = artifacts_result["path"]
    definition_file_path = pathlib.Path(artifact_folder, HERMES_DEFINITIONS_FILE)
    return definition_file_path


### Logging messages
ATHENA_ICEBERG_ANTE_PROCESS_MSG = """
    Athena Iceberg: start loading data to {glue_database}.{glue_table}.
        table location: {table_location}, temp path: {temp_path}
"""


### DuckDB
DUCKDB_DEFAULTS = {
    "memory_limit": "2GB",
    "threads": 4,
    "temp_directory": None,
    "extensions": [],
    "credential_chain": True,
}


def get_duckdb_config() -> dict:
    """Resolve DuckDB settings. Precedence: env vars > hermes_config.yml `duckdb:` block > defaults.

    Env vars: HERMES_DUCKDB_MEMORY_LIMIT, HERMES_DUCKDB_THREADS, HERMES_DUCKDB_TEMP_DIRECTORY.
    """
    cfg = dict(DUCKDB_DEFAULTS)
    try:
        if get_hermes_config_file_path():
            cfg.update((load_hermes_config_file().get("duckdb") or {}))
    except Exception:
        pass
    if os.getenv("HERMES_DUCKDB_MEMORY_LIMIT"):
        cfg["memory_limit"] = os.environ["HERMES_DUCKDB_MEMORY_LIMIT"]
    if os.getenv("HERMES_DUCKDB_THREADS"):
        cfg["threads"] = int(os.environ["HERMES_DUCKDB_THREADS"])
    if os.getenv("HERMES_DUCKDB_TEMP_DIRECTORY"):
        cfg["temp_directory"] = os.environ["HERMES_DUCKDB_TEMP_DIRECTORY"]
    if cfg["temp_directory"]:
        pathlib.Path(cfg["temp_directory"]).mkdir(parents=True, exist_ok=True)
    return cfg
