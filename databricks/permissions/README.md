# Databricks permissions

Working code for the guide "Databricks Permissions Explained: From Metastore to Jobs". It tests each permission layer with test service principals and records the exact errors.

## What is here

| Path | What it holds |
| --- | --- |
| `article.md` | The article draft |
| `notes/facts.md` | Documentation fact sheet by layer, with a URL for every row |
| `sql/` | The demo setup and cleanup |
| `tests/` | The test scripts, their output and `results.md` |
| `diagrams/` | The Unity Catalog hierarchy diagram |
| `workspace-permissions-cheat-sheet.png` | Permission levels for workspace objects |
| `linkedin-image.png` | The LinkedIn image |

## Prerequisites
- A Unity Catalog workspace, a catalog where you can create a schema, a SQL warehouse, and a token that can create service principals and set grants (used for setup only).
- Python 3.9 or above. The scripts use only the standard library.

## Setup
```bash
export DATABRICKS_HOST="https://<workspace-url>"
export DATABRICKS_TOKEN="<token>"      # keep it in your shell only
export WAREHOUSE_ID="<sql-warehouse-id>"
export CATALOG="<catalog>"
```

## Run
| Script | What it does |
| --- | --- |
| `python tests/run_walkthrough.py` | Tests 1 to 4: a request through every layer, inheritance, BROWSE and ownership |
| `python tests/run_more.py` | BROWSE through the API, a group as owner, jobs with a run as identity, CAN VIEW on a job, a workspace admin without SELECT, a row filter and a column mask |

Each script creates its test service principals, runs the checks as them, then revokes every grant and deletes the service principals, the test job, the test group and the test notebook. A secret is created in memory for each service principal and is deleted with it.

## Expected result
- Each missing layer gives its own error, in order: the SQL entitlement (HTTP 403), `USE CATALOG`, `USE SCHEMA`, `SELECT`.
- A table created after `GRANT SELECT ON SCHEMA` is readable without a new grant.
- A job whose run as identity has no `SELECT` fails, although the person who starts it can read the table.
- A workspace admin without `SELECT` cannot read the table or grant itself access.

## Cleanup
```bash
# the scripts clean up after themselves; this removes the demo schema
```
```sql
DROP SCHEMA IF EXISTS <catalog>.perm_demo CASCADE;
```
