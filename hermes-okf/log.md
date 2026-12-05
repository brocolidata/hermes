# Hermes Knowledge Bundle — Log

## 2025-07-17

- Initialized OKF v0.2 knowledge bundle for the Hermes EL framework codebase
- Documented core modules: pipeline, connectors, settings, exceptions, utils, logging
- Documented all plugins: custom source, object storage destinations (generic, S3, local), Athena Iceberg destination
- Documented utility plugins: CLI, artifact parser
- Documented architecture overview and test suite

## DuckDB refactor

- Replaced pandas/fsspec/awswrangler data flow with per-run DuckDB connection and Relation objects
- Added `BaseSource.to_tabular`, `hermes/duckdb_utils.py`, DuckDB settings
- Updated object storage, S3, local storage, Athena Iceberg and custom source docs

## PDF source

- Added `pdf_source` plugin (`type: pdf`): requests.Session config + user pdfplumber parser function
- Added `plugins/sources/pdf-source.md` and linked it from the plugin indexes
