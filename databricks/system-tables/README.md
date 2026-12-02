# Databricks system tables

Working code for two guides: "Databricks System Tables Explained: What Each One Answers" (Part 1) and "Find the Databricks Tables Using Your Storage" (Part 2, the table metrics history system table).

The table metrics history system table (`system.storage.table_metrics_history`) became generally available on November 25, 2026. Configurable system table retention became generally available on November 18, 2026.

## What is here

| Path | What it holds |
| --- | --- |
| `article-part1.md`, `article-part2.md` | The article drafts |
| `notes/facts.md` | Documentation fact sheet: every system table, with status, retention, scope, streaming and key columns, plus access, cost, retention and streaming notes |
| `sql/part1/` | Nine queries, one per question in Part 1 |
| `sql/part2/` | Six storage queries for Part 2 |
| `tests/` | Probe, query runner, demo tables and VACUUM test, their output, and `results.md` |
| `screenshots/` | One result image for every query, with emails, IDs and URLs masked. Part 1 images are SQL editor captures; Part 2 images are rendered from the saved results until the December 3 recheck |
| `diagrams/` | The system catalog diagram |
| `linkedin-image-part1.png`, `linkedin-image-part2.png` | LinkedIn images |

## Prerequisites

- A Unity Catalog workspace with the system schemas enabled and `SELECT` on the schemas you query.
- A SQL warehouse (serverless is fine) and a token that can run statements on it.
- Python 3.9 or above. The scripts use only the standard library.
- Serverless compute for the table metrics history table to fill its size columns.

## Setup

```bash
export DATABRICKS_HOST="https://<workspace-url>"
export DATABRICKS_TOKEN="<token>"       # keep it in your shell only
export WAREHOUSE_ID="<sql-warehouse-id>"
export CATALOG="<catalog>"             # used by the demo tables
```

## Run

| Script | What it does |
| --- | --- |
| `python tests/probe.py` | Lists the system schemas and tables, and counts the rows in each |
| `python tests/run_queries.py sql/part1 <catalog>.<schema>.<table>` | Runs the Part 1 queries and saves the masked results and a result card for each |
| `python tests/run_queries.py sql/part2` | Runs the Part 2 queries |
| `python tests/storage_demo.py` | Creates four small tagged tables in `<catalog>.storage_demo` and runs the VACUUM setup |
| `python tests/vacuum_check.py` | Counts the files VACUUM would remove, vacuums, and counts again |

## Expected result

- The probe lists every table in the `system` catalog and whether you can query it.
- Each query returns up to ten rows. A table with no data on your account returns no rows.
- Tables created by `storage_demo.py` appear in the table metrics history after the next daily snapshot.
- After VACUUM, the dry run lists no more files, and `DESCRIBE DETAIL` reports the same active files and bytes.

## Cleanup

```sql
DROP SCHEMA IF EXISTS <catalog>.storage_demo CASCADE;
```
