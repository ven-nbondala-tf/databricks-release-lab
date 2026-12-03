# Databricks REPLACE USING flows

Working code for the guide "Databricks REPLACE USING Flows: Reload Snapshots by Key". It loads store inventory snapshots from a volume into a streaming table with a REPLACE USING flow, and compares the result with MERGE and AUTO CDC.

REPLACE USING flows became generally available on December 1, 2026. They need Databricks Runtime 18.2 or above.

## What is here

| Path | What it holds |
| --- | --- |
| `article.md` | The article draft |
| `notes/facts.md` | Documentation fact sheet with URLs |
| `data/` | The eight snapshot files for the five steps (made up) |
| `sql/` | Setup, the streaming table, the MERGE comparison and the pipeline |
| `tests/` | The scripts, their output and `results.md` |
| `diagrams/` | The two diagrams |
| `linkedin-image.png` | The LinkedIn image |

## Prerequisites
- A Unity Catalog workspace, a catalog where you can create a schema and a volume, and a SQL warehouse or serverless compute on Databricks Runtime 18.2 or above.
- Python 3.9 or above. The scripts use only the standard library.

## Setup
```bash
export DATABRICKS_HOST="https://<workspace-url>"
export DATABRICKS_TOKEN="<token>"      # keep it in your shell only
export WAREHOUSE_ID="<sql-warehouse-id>"
export CATALOG="<catalog>"
python tests/make_data.py
```

## Run
| Script | What it does |
| --- | --- |
| `python tests/run_replace.py` | Five steps on a standalone streaming table with a REPLACE USING flow, with the table printed after each step |
| `python tests/run_equal_batches.py` | The same sequence value in two separate refreshes |
| `python tests/run_merge.py` | The same steps with a hand-written MERGE, complete and naive |
| `python tests/run_pipeline.py` | The same steps in a serverless pipeline, with REPLACE USING and AUTO CDC side by side |

## Expected result
- After step 2, S1 has four rows and the P5 row is gone. S2 and S3 are unchanged.
- The late snapshot in step 3 changes nothing.
- Two snapshots with the same date in step 4 are both kept.
- S4 is added in step 5. The final table has 22 rows.

## Cleanup
```bash
python tests/cleanup.py --all   # deletes the pipeline, its notebook, and the schema with its tables and volume
```
