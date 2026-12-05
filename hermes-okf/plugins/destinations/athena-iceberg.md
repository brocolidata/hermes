---
type: Plugin
title: Athena Iceberg Destination
description: AWS Athena Iceberg table destination using AWS Data Wrangler
resource: plugins/destinations/athena_iceberg/athena_iceberg_destination/connector.py
tags: [plugin, destination, athena, iceberg, aws, data-lake]
status: stable
generated: { by: "pi/claude-sonnet-4-20250514", at: "2025-07-17T00:00:00Z" }
---

# Athena Iceberg Destination

Loads DuckDB relations into Glue-catalogued Iceberg tables (queryable from Athena) using DuckDB's `iceberg` extension (`ATTACH ... ENDPOINT_TYPE glue`, then `CREATE TABLE AS` / `INSERT INTO`). Requires `account_id` in config.

## Entry Point

```toml
[project.entry-points."hermes_plugins.destinations"]
athena_iceberg = "athena_iceberg_destination:AthenaIcebergDestination"
```

**Type in YAML config:** `athena_iceberg`

## Class: `AthenaIcebergDestination`

Extends [BaseDestination](/core/connectors.md).

**`data_stage`:** `"processed"` — receives a DuckDB `Relation` (post-processing by the source connector).

### Configuration

| Key              | Description                                  | Required |
|------------------|----------------------------------------------|----------|
| `glue_database`  | AWS Glue database name                       | yes      |
| `table_location` | S3 base path for Iceberg table storage       | yes      |
| `temp_path`      | S3 temp path for Athena write operations     | yes      |
| `workgroup`      | Athena workgroup (default: `"primary"`)      | no       |

### Key Methods

| Method                                              | Description                                            |
|-----------------------------------------------------|--------------------------------------------------------|
| `load(source_name, table_name, data: Relation, con)` | Attaches the Glue catalog, then creates or appends to the Iceberg table |
| `_get_full_table_location(source, table)`           | `{table_location}/{source}/{table}/`                   |
| `_get_full_temp_path(source, table)`                | `{temp_path}/{source}/{table}/`                        |

### Write Behavior

`table_location` / `temp_path` are kept for logging only. Previously used `awswrangler.athena.to_iceberg()` with:
- `table_type = "ICEBERG"`
- `mode = "append"`
- `keep_files = False`
- `schema_evolution = True`

### Dependencies

- `duckdb` (httpfs, aws, iceberg extensions)

## Exceptions

`AthenaIcebergDestinationError` wraps `DestinationError` with Athena-specific context.
