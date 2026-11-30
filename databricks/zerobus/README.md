# Databricks Zerobus Ingest

Working code for the guide "Zerobus Ingest in Databricks: Events to Delta, No Kafka". It sends order events into a managed Delta table with the Python SDK (JSON and protobuf) and with REST, and tests schema errors and duplicates.

Zerobus Ingest into default storage is generally available as of November 2, 2026.

## What is here

| Path | What it holds |
| --- | --- |
| `article.md` | The article draft |
| `notes/facts.md` | Documentation fact sheet, one row per claim, with URLs |
| `tests/` | Producer and test scripts, their output, and `results.md` |
| `screenshots/` | Catalog Explorer: table details, grants, sample rows (IDs and emails hidden) |
| `diagrams/` | Mermaid sources and PNGs for the two diagrams |
| `linkedin-image.html`, `linkedin-image.png` | The LinkedIn image |

## Prerequisites

- A Unity Catalog workspace where Zerobus Ingest is available. Serverless and default storage are enough.
- A SQL warehouse and a catalog where you can create a schema.
- A token that can create service principals and grants (used for setup only).
- Python 3.9 or above.

## Setup

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install databricks-zerobus-ingest-sdk databricks-sdk protobuf grpcio-tools pyarrow requests

cp ../../.env.example .env   # or export the variables below directly
export DATABRICKS_HOST="https://<workspace-url>"
export DATABRICKS_TOKEN="<setup token>"       # keep it in your shell only
export WAREHOUSE_ID="<sql-warehouse-id>"
export CATALOG="<catalog>"
export ZEROBUS_WORKSPACE_ID="<workspace-id>"
export ZEROBUS_REGION="<region>"
```

The endpoint is `https://<workspace-id>.zerobus.<region>.azuredatabricks.net`. If yours differs, set `ZEROBUS_ENDPOINT` to the full URL.

The scripts create a service principal and give each script its own OAuth secret that lasts one hour. The secret stays in memory and is deleted when the script ends. Nothing is written to disk except the service principal's IDs in `tests/.sp.json` (ignored by git).

In our test, the Python SDK requested the `all-apis` scope when it signed in, so a secret scoped only to `zerobus` was refused with `access_denied`. The scripts therefore create a secret without a scope restriction. `python tests/probe.py zerobus` reproduces the refusal with a `zerobus` scoped secret.

The saved outputs in `tests/` were captured before the scripts were simplified to this sign-in, so rerun them to refresh the numbers.

## Run

`tests/run_all.sh` runs the main sequence on a fresh table. You can also run each script on its own:

| Order | Script | What it does |
| --- | --- | --- |
| 0 | `probe.py` | Creates a small table and sends one record |
| 1 | `setup_table.py` | Creates `order_events` with liquid clustering, the service principal and the grants |
| 2 | `send_json.py` | Sends 1,000 events as JSON and prints the timings |
| 3 | `make_proto.py`, `send_proto.py` | Generates a protobuf schema from the table and sends the same events |
| 4 | `send_rest.py` | Sends over REST: one record, a batch, JSONL, and two error cases |
| 5 | `schema_rules.py` | Adds a column on an open stream and sends wrong-type records |
| 6 | `dedupe.py` | Sends the same events twice and creates a view and a materialized view that remove duplicates |
| 7 | `timings.py` | Repeats the JSON and protobuf runs five times |
| 8 | `usage.py` | Reads the Zerobus system tables and billing usage |

## Expected result

- All 1,000 events are acknowledged in about half a second and appear in the table within a few seconds.
- Protobuf sends about 40 percent of the JSON bytes.
- The wrong-type records fail with `NonRetriableException` and error code 4044 or 4045.
- The same events sent twice give twice the rows and the same number of distinct `event_id` values. The view and the materialized view return one row per event.

Outputs from a real run are in `tests/*_output.txt`, and the summary is in `tests/results.md`.

## Cleanup

```bash
python tests/cleanup.py   # deletes the service principal and tests/.sp.json
```

The table is not dropped by that script. Drop it when you no longer need it:

```sql
DROP MATERIALIZED VIEW IF EXISTS <catalog>.zerobus_demo.order_events_dedup;
DROP VIEW IF EXISTS <catalog>.zerobus_demo.order_events_deduped;
DROP TABLE IF EXISTS <catalog>.zerobus_demo.order_events;
DROP TABLE IF EXISTS <catalog>.zerobus_demo.probe_events;
```
