---
type: Python Module
title: Pipeline Engine
description: Core pipeline orchestration with separate static configuration and execution runtime
resource: hermes/pipeline.py
tags: [core, pipeline, orchestration, scheduling]
status: stable
generated: { by: "pi/claude-sonnet-4-20250514", at: "2025-07-17T00:00:00Z" }
---

# Pipeline Engine

> **DuckDB:** each `PipelineRun` owns a per-run in-memory DuckDB connection (`hermes.duckdb_utils.create_connection`; memory_limit/threads/temp_directory from `settings.get_duckdb_config()`, extensions taken from the destinations' `extensions`). It is passed as `con` to `BaseSource.extract` and `BaseDestination.load`, and closed at the end of `run()`. Sources must implement `to_tabular`.

The pipeline module is the heart of Hermes. It provides two classes that separate **configuration** from **execution**.

## Classes

### `Pipeline`

Represents a static data pipeline configuration. Constructed from an OmegaConf `DictConfig` loaded from `definitions.json`.

| Attribute                 | Type                  | Description                                      |
|---------------------------|-----------------------|--------------------------------------------------|
| `pipeline_name`           | `str`                 | Name of the pipeline                             |
| `schedule`                | `str`                 | Cron expression for scheduling                   |
| `sources_tables`          | `dict[str, list]`     | Map of source name → list of table names         |
| `destinations_names`      | `list[str]`           | List of destination connector names              |
| `sources_connectors`      | `list[BaseSource]`    | Loaded source connector instances                |
| `destinations_connectors` | `list[BaseDestination]` | Loaded destination connector instances         |

**Key methods:**

- `create_run(run_context=None) → PipelineRun` — Factory method that computes a cron-based time window and returns a `PipelineRun` instance.

### `PipelineRun`

Manages the lifecycle and state of a single pipeline execution.

| Attribute     | Type         | Description                                 |
|---------------|--------------|---------------------------------------------|
| `pipeline`    | `Pipeline`   | Parent pipeline configuration               |
| `run_context` | `dict`       | Runtime context including time window        |
| `successes`   | `list[dict]` | Records of successful step completions       |
| `errors`      | `list[dict]` | Records of step failures with error details  |

**Key methods:**

- `run() → dict` — Iterates over the Cartesian product of `(sources × destinations)` and executes each table extraction/load step. Returns `{"successes": [...], "errors": [...]}`.
- `_execute_step(table_name, source, destination)` — Handles a single table EL step: extract → process → load.
- `_process_extract(extract, source, table, stage)` — Routes raw vs. processed data based on the destination's `data_stage`.

## Execution Flow

```mermaid
flowchart TD
    A["Pipeline.create_run()"] --> B["Compute cron window via croniter"]
    B --> C["Return PipelineRun"]
    C --> D{"For each (source, destination)\nin product(sources, destinations)"}
    D --> E{"For each table\nin source_tables"}
    E --> F["_execute_step(table, source, destination)"]
    F --> G["source.extract(table, run_context)"]
    G --> H["_process_extract(data, source, table, stage)"]
    H --> I["destination.load(source_name, table, data)"]
    I --> E
```

## Module-Level Functions

- `get_pipeline(pipeline_name: str) → Pipeline` — Looks up a pipeline by name from `definitions.json`. Raises `PipelineError` if not found.
