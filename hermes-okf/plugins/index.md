# Plugins

Hermes plugins are independently packaged Python modules discovered at runtime via entry points.

## Sources
* [Custom Source](/plugins/sources/custom-source.md) — Extract data using user-defined Python functions
* [PDF Source](/plugins/sources/pdf-source.md) — Download PDFs via requests.Session and parse them with a user pdfplumber function

## Destinations
* [Generic Object Storage](/plugins/destinations/generic-object-storage.md) — Abstract base for object storage destinations
* [S3 Destination](/plugins/destinations/s3.md) — AWS S3 destination connector
* [Local Storage Destination](/plugins/destinations/local-storage.md) — Local filesystem destination connector
* [Athena Iceberg Destination](/plugins/destinations/athena-iceberg.md) — AWS Athena Iceberg table destination

## Utils
* [Hermes CLI](/plugins/utils/hermes-cli.md) — Command-line interface for project management and pipeline execution
* [Artifact Parser](/plugins/utils/artifact-parser.md) — Pipeline artifact/definition file parser and validator
