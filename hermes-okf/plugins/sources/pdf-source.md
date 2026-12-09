---
type: Plugin
title: PDF Source
description: Source connector that downloads a PDF through a configurable requests.Session and parses it with a user-defined pdfplumber function
resource: plugins/sources/pdf/pdf_source/connector.py
tags: [plugin, source, pdf, pdfplumber, requests, extraction]
status: stable
generated: { by: "pi/claude", at: "2025-07-18T00:00:00Z" }
---

# PDF Source

Downloads one PDF per table (e.g. a daily stock market bulletin) and runs a user-defined parser function on the opened `pdfplumber.PDF`. The parser module is loaded like the [Custom Source](/plugins/sources/custom-source.md).

## Entry Point

```toml
[project.entry-points."hermes_plugins.sources"]
pdf = "pdf_source.connector:PdfSource"
```

**Type in YAML config:** `pdf`. Dependencies: `requests`, `pdfplumber`.

## Configuration

| Key           | Description                                                              | Required |
|---------------|--------------------------------------------------------------------------|----------|
| `module_path` | Path of the parser module, relative to the custom connectors folder      | yes      |
| `parser`      | Name of the parser function in the module                                | yes      |
| `session`     | Attributes set on `requests.Session`: `headers`, `verify`, `auth`, `proxies`, `cert`, `params`, `cookies`, `max_redirects`, `trust_env` | no |
| `tables`      | List of table definitions                                                | yes      |

Unknown `session` keys raise `PdfSourceError`.

### Table Definition

| Key              | Description                                                                 | Required |
|------------------|-----------------------------------------------------------------------------|----------|
| `name`           | Table name used downstream                                                  | yes      |
| `url`            | URL, formatted with `str.format(**run_context)` (e.g. `{start_timestamp:%Y%m%d}`) | yes |
| `method`         | HTTP method (default `GET`)                                                 | no       |
| `timeout`        | Request timeout in seconds (default 30)                                     | no       |
| `request_kwargs` | Extra kwargs for `Session.request`                                          | no       |
| `kwargs`         | Keyword arguments forwarded to the parser                                   | no       |
| `data_key`       | Key of the extract output dict (default `data`)                             | no       |

## Parser Function

```python
def parse_bulletin(pdf: pdfplumber.PDF, run_context: dict, **kwargs) -> list[dict]: ...
```

The return value must be tabular (list of dicts, DataFrame, Arrow table or Relation).

## Class: `PdfSource`

Extends [BaseSource](/core/connectors.md).

| Method                          | Description                                                             |
|---------------------------------|-------------------------------------------------------------------------|
| `extract(table_name, context)`  | Builds the session, downloads the PDF, runs the parser, returns `{data_key: parsed}` |
| `to_tabular(raw_data, table)`   | Identity — parser output is already tabular                             |
| `process_data(raw_data)`        | Returns the parser output as is                                         |
| `_get_table_config(table_name)` | Looks up table configuration by name                                    |

One HTTP request per table; no retries. Dates come from the pipeline schedule window via `run_context`.

## Exceptions

`PdfSourceError` wraps `SourceError` with source name and process step (`initialization`, `url formatting`, `download`, `parsing`). Errors are collected per step by the pipeline run.
