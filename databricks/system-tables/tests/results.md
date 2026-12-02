# System tables test results

Run on 2026-12-01 and 2026-12-02 (UTC) on a serverless SQL warehouse. Queries are in `sql/part1` and `sql/part2`; the saved results are in `tests/results/` and the output files in this folder.
Part 1 result images in `screenshots/part1-*.png` are real SQL editor captures of the same queries, with emails, IDs and personal names masked. Part 2 images (`screenshots/part2-*.png`) are still rendered from the saved results (query and result table, with emails, UUIDs and long IDs masked) until the December 3 recheck.

## Probe: tables found here against the docs
`SHOW SCHEMAS IN system` returns: access, ai, ai_gateway, billing, compute, lakeflow, mlflow, query, serving, sharing, storage (plus information_schema). The `ai` schema has no tables.
39 tables exist here and every one can be queried. 21 of them have rows and 18 are empty.
The docs index lists 47 tables (excluding the 10 `system.lakebase` tables). 9 of them do not exist here: `alert.alert_evaluation_history`, `alert.alerts`, `data_classification.results`, `data_quality_monitoring.table_results`, `lakeflow_pipeline_events_preview.pipeline_events`, `marketplace.listing_access_events`, `marketplace.listing_funnel_events`, `replication.states`, `tags.governed_tags`.
1 table exists here that the docs index does not list: `system.billing.account_prices`.

| Table | Can query | Rows | Docs index |
|---|---|---|---|
| `system.access.assistant_events` | yes | 223 | listed |
| `system.access.audit` | yes | 95410 | listed |
| `system.access.clean_room_events` | yes | 0 | listed |
| `system.access.column_lineage` | yes | 6806 | listed |
| `system.access.inbound_network` | yes | 0 | listed |
| `system.access.outbound_network` | yes | 0 | listed |
| `system.access.table_lineage` | yes | 1415 | listed |
| `system.access.workspaces_latest` | yes | 1 | listed |
| `system.ai_gateway.external_model_spend` | yes | 0 | listed |
| `system.ai_gateway.usage` | yes | 0 | listed |
| `system.billing.account_prices` | yes | 0 | not in the docs index |
| `system.billing.attributed_cost` | yes | 0 | listed |
| `system.billing.list_prices` | yes | 892 | listed |
| `system.billing.usage` | yes | 2663 | listed |
| `system.compute.clusters` | yes | 0 | listed |
| `system.compute.instance_events` | yes | 0 | listed |
| `system.compute.instance_pools` | yes | 0 | listed |
| `system.compute.node_timeline` | yes | 0 | listed |
| `system.compute.node_types` | yes | 653 | listed |
| `system.compute.warehouse_events` | yes | 342 | listed |
| `system.compute.warehouses` | yes | 1 | listed |
| `system.lakeflow.job_run_timeline` | yes | 217 | listed |
| `system.lakeflow.job_task_run_timeline` | yes | 280 | listed |
| `system.lakeflow.job_tasks` | yes | 127 | listed |
| `system.lakeflow.jobs` | yes | 72 | listed |
| `system.lakeflow.pipeline_update_timeline` | yes | 72 | listed |
| `system.lakeflow.pipelines` | yes | 35 | listed |
| `system.lakeflow.zerobus_ingest` | yes | 76 | listed |
| `system.lakeflow.zerobus_stream` | yes | 166 | listed |
| `system.mlflow.experiments_latest` | yes | 0 | listed |
| `system.mlflow.run_metrics_history` | yes | 0 | listed |
| `system.mlflow.runs_latest` | yes | 0 | listed |
| `system.query.history` | yes | 2059 | listed |
| `system.serving.endpoint_usage` | yes | 0 | listed |
| `system.serving.served_entities` | yes | 0 | listed |
| `system.sharing.materialization_history` | yes | 0 | listed |
| `system.storage.auto_upgrade_operations_history` | yes | 0 | listed |
| `system.storage.predictive_optimization_operations_history` | yes | 110 | listed |
| `system.storage.table_metrics_history` | yes | 669 | listed |

## Part 1 queries (`sql/part1`)
All nine returned rows, so none was skipped.
1. Spend by product (30 days, list price): SQL, JOBS, INTERACTIVE, DLT, PREDICTIVE_OPTIMIZATION and DEFAULT_STORAGE are the largest products. The join on `list_prices` matches on sku_name, usage_unit and the price window.
2. Permission changes (30 days): action `updatePermissions` under service `unityCatalog`. The docs' diagnostic log reference also lists `grantPermission`, `revokePermission`, `denyPermission` and `changeSecurableOwner` under service `sqlPermissions`; those returned no rows here.
3. Readers of `<catalog>.zerobus_demo.order_events`: 85 reads with no entity type (queries and notebooks) and 6 from a pipeline.
4. Slowest queries (7 days): the slowest finished queries took 20 to 49 seconds, mostly materialized view refreshes.
5. Failed job runs (30 days): 24 runs ended in ERROR. The job name is empty for a deleted job, because the query takes names from the latest `jobs` row.
6. Pipeline update durations: 72 updates; the slowest ran 23 minutes. 6 updates failed.
7. Warehouse events: STARTING, RUNNING, SCALED_UP, SCALED_DOWN, STOPPING and STOPPED events, about 56 to 59 of each in 30 days.
8. Predictive optimization (30 days): 108 ANALYZE, 1 CLUSTERING and 1 DATA_SKIPPING_COLUMN_SELECTION operations.
9. Zerobus ingest per table: 75 commits and 26,702 records for `order_events` (matches the Zerobus guide).
Notes: `jobs` and `pipelines` keep one row per change, so the queries take the latest row with `QUALIFY ROW_NUMBER()`. `job_run_timeline` has one row per time slice of a run, so the queries aggregate by `run_id`.

## Part 2: table metrics history
- Columns here match the docs page. `total_bytes`, `total_files` and `metric_type` are NULL for every row, as the docs say for accounts without the Private Preview. `vacuumable_bytes` and `time_travel_bytes` are also NULL here, although the page lists them without that note.
- Snapshots: one per table per day, generated at about 00:21 UTC (`record_generation_time`). 57 tables over 2026-11-04 to 2026-12-02, 48 in the latest snapshot. Tables created on a day first appear in the next snapshot.
- Coverage: managed tables, materialized views and streaming tables (41, 5 and 2 in the latest snapshot).
- Docs: last access or last read is not a column on any system table page. Query 5 of Part 2 uses `access.table_lineage` as a stand-in and says so.
- Growth: this workspace is small (1.2 MB active in the latest snapshot), so growth over 30 days is about 0 MB for almost every table. A dropped table with 13.7 GB of active data still shows in earlier snapshots, and it is left out of the latest-snapshot queries because of `table_dropped_time IS NULL` and the latest snapshot filter.
- Team tag: no table carried a `team` tag, so the tag query returned one `untagged` group. `storage_demo.py` created four tagged demo tables (`events_big`, `orders_small`, `stale_export`, `vacuum_test` in `<catalog>.storage_demo`) that appear after the next snapshot.
- VACUUM test (`vacuum_check_output.txt`): after rewriting the table, `VACUUM DRY RUN` listed 16 files to remove; after `VACUUM` it listed 0. `DESCRIBE DETAIL` reports the same 8 active files and 7,405,147 bytes before and after, so VACUUM does not change active bytes. The history table's size columns for removed files (`vacuumable_bytes`, `total_bytes`) are NULL here, so the change cannot be seen in this table. Recheck on the next snapshots is recorded below once done.

## Differences from the docs
- The index says system tables are free to query, but the AI Gateway usage page says `system.ai_gateway.usage` is a billed feature. Default access is described differently on the index, MLflow, data quality, pipeline events and Zerobus pages. See `notes/facts.md`.
- Part 2 title: the requested title puts "Databricks" sixth; the guide uses "Find the Databricks Tables Using Your Storage" so that it is in the first five words.
- No system table page documents last access.
- `vacuumable_bytes` and `time_travel_bytes` are NULL here.
- `system.billing.account_prices` exists here and is not in the docs index.

## Not done
- Part 2 has no SQL editor captures yet, only rendered results. They are replaced after the December 3 recheck.
- Retention setting (account admin, 30 to 3,650 days) was not changed or tested; it is described from the Nov 18, 2026 release note.
- The Zerobus table and the demo tables were left in place.
