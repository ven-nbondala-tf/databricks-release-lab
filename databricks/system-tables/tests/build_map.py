#!/usr/bin/env python3
"""Build notes/system-tables-map.csv, .json and .md: every system table in the docs index and every table found here.
Reads notes/facts.md (docs), tests/probe_output.txt (this workspace) and the join keys below. No credentials needed."""
import csv, json, os, re

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
facts = open(os.path.join(ROOT, "notes/facts.md")).read().splitlines()
docs = {}
for line in facts:
    m = re.match(r"\| (system\.[a-z_]+\.[a-z_]+) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \| (.*?) \|", line)
    if m:
        docs[m.group(1)] = {"records": m.group(2), "status": m.group(3), "retention": m.group(4), "scope": m.group(5), "page": m.group(8)}
LAKEBASE = {
    "active_session_history": "Sampled snapshots of active Postgres backend state, including what each session is running and waiting on.",
    "wait_event_counters": "Per-window counts and durations for Postgres wait events.",
    "plan_history": "Captured query executions and their plans.",
    "pg_stat_statements_counters": "Per-window execution statistics for normalized statements.",
    "ddl_history": "Captured top-level DDL and schema-change events.",
    "database_counters": "Per-window Postgres database counter deltas.",
    "database_gauges": "Point-in-time Postgres database values.",
    "compute_counters": "Per-window compute and host counter deltas.",
    "compute_gauges": "Point-in-time compute capacity and health values.",
    "postgres_logs": "Structured Postgres log events.",
}
for name, text in LAKEBASE.items():
    docs[f"system.lakebase.{name}"] = {"records": text, "status": "Beta", "retention": "7 days", "scope": "Regional", "page": "/admin/system-tables/lakebase"}

here = {}
for line in open(os.path.join(ROOT, "tests/probe_output.txt")):
    m = re.match(r"\s+(system\.\w+\.\w+)\s+rows=(\d+)", line)
    if m:
        here[m.group(1)] = int(m.group(2))

# Join keys: "this column = other table.column". Struct fields use dot paths. Only columns that exist in the docs or in this workspace.
J = {
 "system.billing.usage": ["sku_name = system.billing.list_prices.sku_name (also usage_unit = usage_unit, and usage_start_time within price_start_time and price_end_time)", "sku_name = system.billing.account_prices.sku_name", "sku_name = system.billing.attributed_cost.sku_name", "usage_metadata.job_id = system.lakeflow.jobs.job_id", "usage_metadata.job_run_id = system.lakeflow.job_run_timeline.run_id", "usage_metadata.warehouse_id = system.compute.warehouses.warehouse_id", "usage_metadata.cluster_id = system.compute.clusters.cluster_id", "usage_metadata.instance_pool_id = system.compute.instance_pools.instance_pool_id", "usage_metadata.dlt_pipeline_id = system.lakeflow.pipelines.pipeline_id", "usage_metadata.dlt_update_id = system.lakeflow.pipeline_update_timeline.update_id", "usage_metadata.endpoint_id = system.serving.served_entities.endpoint_id", "usage_metadata.central_clean_room_id = system.access.clean_room_events.central_clean_room_id", "workspace_id = system.access.workspaces_latest.workspace_id"],
 "system.billing.list_prices": ["sku_name = system.billing.usage.sku_name", "sku_name = system.billing.account_prices.sku_name", "sku_name = system.billing.attributed_cost.sku_name"],
 "system.billing.account_prices": ["sku_name = system.billing.list_prices.sku_name", "sku_name = system.billing.usage.sku_name"],
 "system.billing.attributed_cost": ["sku_name = system.billing.usage.sku_name", "usage_metadata.statement_id = system.query.history.statement_id", "usage_metadata.warehouse_id = system.compute.warehouses.warehouse_id", "usage_metadata.job_id = system.lakeflow.jobs.job_id", "usage_metadata.job_run_id = system.lakeflow.job_run_timeline.run_id", "usage_metadata.pipeline_id = system.lakeflow.pipelines.pipeline_id", "usage_metadata.update_id = system.lakeflow.pipeline_update_timeline.update_id", "usage_metadata.alert_id = system.alert.alerts.alert_id"],
 "system.access.audit": ["workspace_id = system.access.workspaces_latest.workspace_id"],
 "system.access.table_lineage": ["statement_id = system.query.history.statement_id", "statement_id = system.access.column_lineage.statement_id", "source_table_catalog, source_table_schema, source_table_name = system.storage.table_metrics_history.catalog_name, schema_name, table_name (same with target_table_*)", "entity_metadata.job_info.job_id = system.lakeflow.jobs.job_id", "entity_metadata.job_info.job_run_id = system.lakeflow.job_run_timeline.run_id", "entity_metadata.dlt_pipeline_info.dlt_pipeline_id = system.lakeflow.pipelines.pipeline_id", "entity_metadata.dlt_pipeline_info.dlt_update_id = system.lakeflow.pipeline_update_timeline.update_id", "entity_metadata.alert_id = system.alert.alerts.alert_id"],
 "system.access.column_lineage": ["statement_id = system.query.history.statement_id", "statement_id = system.access.table_lineage.statement_id", "source_table_catalog, source_table_schema, source_table_name = system.storage.table_metrics_history.catalog_name, schema_name, table_name (same with target_table_*)", "entity_metadata.job_info.job_id = system.lakeflow.jobs.job_id"],
 "system.access.workspaces_latest": ["workspace_id = workspace_id on every workspace-scoped system table"],
 "system.access.clean_room_events": ["central_clean_room_id = system.billing.usage.usage_metadata.central_clean_room_id"],
 "system.query.history": ["statement_id = system.access.table_lineage.statement_id", "statement_id = system.access.column_lineage.statement_id", "statement_id = system.billing.attributed_cost.usage_metadata.statement_id", "compute.warehouse_id = system.compute.warehouses.warehouse_id", "compute.warehouse_id = system.compute.warehouse_events.warehouse_id"],
 "system.compute.warehouses": ["warehouse_id = system.compute.warehouse_events.warehouse_id", "warehouse_id = system.query.history.compute.warehouse_id", "warehouse_id = system.billing.usage.usage_metadata.warehouse_id"],
 "system.compute.warehouse_events": ["warehouse_id = system.compute.warehouses.warehouse_id", "warehouse_id = system.query.history.compute.warehouse_id"],
 "system.compute.clusters": ["cluster_id = system.compute.node_timeline.cluster_id", "cluster_id = system.compute.instance_events.cluster_id", "cluster_id = system.billing.usage.usage_metadata.cluster_id", "cluster_id = system.lakeflow.pipeline_update_timeline.compute.cluster_id"],
 "system.compute.node_timeline": ["cluster_id = system.compute.clusters.cluster_id", "instance_id = system.compute.instance_events.instance_id", "node_type = system.compute.node_types.node_type"],
 "system.compute.node_types": ["node_type = system.compute.node_timeline.node_type", "node_type = system.compute.instance_events.node_type", "node_type = system.compute.instance_pools.node_type"],
 "system.compute.instance_events": ["instance_pool_id = system.compute.instance_pools.instance_pool_id", "cluster_id = system.compute.clusters.cluster_id", "instance_id = system.compute.node_timeline.instance_id", "node_type = system.compute.node_types.node_type"],
 "system.compute.instance_pools": ["instance_pool_id = system.compute.instance_events.instance_pool_id", "instance_pool_id = system.billing.usage.usage_metadata.instance_pool_id", "node_type = system.compute.node_types.node_type"],
 "system.lakeflow.jobs": ["job_id = system.lakeflow.job_tasks.job_id", "job_id = system.lakeflow.job_run_timeline.job_id", "job_id = system.lakeflow.job_task_run_timeline.job_id", "job_id = system.billing.usage.usage_metadata.job_id", "job_id = system.alert.alert_evaluation_history.job_id"],
 "system.lakeflow.job_tasks": ["job_id, task_key = system.lakeflow.job_task_run_timeline.job_id, task_key", "job_id = system.lakeflow.jobs.job_id"],
 "system.lakeflow.job_run_timeline": ["job_id = system.lakeflow.jobs.job_id", "run_id = system.lakeflow.job_task_run_timeline.job_run_id", "run_id = system.billing.usage.usage_metadata.job_run_id", "compute[].warehouse_id = system.compute.warehouses.warehouse_id", "compute[].cluster_id = system.compute.clusters.cluster_id"],
 "system.lakeflow.job_task_run_timeline": ["job_run_id = system.lakeflow.job_run_timeline.run_id", "job_id, task_key = system.lakeflow.job_tasks.job_id, task_key", "job_id = system.lakeflow.jobs.job_id"],
 "system.lakeflow.pipelines": ["pipeline_id = system.lakeflow.pipeline_update_timeline.pipeline_id", "pipeline_id = system.lakeflow_pipeline_events_preview.pipeline_events.pipeline_id", "pipeline_id = system.billing.usage.usage_metadata.dlt_pipeline_id"],
 "system.lakeflow.pipeline_update_timeline": ["pipeline_id = system.lakeflow.pipelines.pipeline_id", "update_id = system.lakeflow_pipeline_events_preview.pipeline_events.update_id", "update_id = system.billing.usage.usage_metadata.dlt_update_id", "compute.cluster_id = system.compute.clusters.cluster_id"],
 "system.lakeflow_pipeline_events_preview.pipeline_events": ["pipeline_id = system.lakeflow.pipelines.pipeline_id", "update_id = system.lakeflow.pipeline_update_timeline.update_id"],
 "system.lakeflow.zerobus_ingest": ["table_id = system.storage.table_metrics_history.table_id", "table_id = system.storage.predictive_optimization_operations_history.table_id", "table_id = system.lakeflow.zerobus_stream.table_id", "stream_id = system.lakeflow.zerobus_stream.stream_id"],
 "system.lakeflow.zerobus_stream": ["table_id = system.storage.table_metrics_history.table_id", "table_id = system.lakeflow.zerobus_ingest.table_id", "stream_id = system.lakeflow.zerobus_ingest.stream_id"],
 "system.storage.table_metrics_history": ["table_id = system.storage.predictive_optimization_operations_history.table_id", "table_id = system.storage.auto_upgrade_operations_history.table_id", "table_id = system.lakeflow.zerobus_ingest.table_id", "table_id = system.data_quality_monitoring.table_results.table_id", "catalog_name, schema_name, table_name = system.access.table_lineage.source_table_catalog, source_table_schema, source_table_name", "catalog_name, schema_name, table_name = system.data_classification.results.catalog_name, schema_name, table_name"],
 "system.storage.predictive_optimization_operations_history": ["table_id = system.storage.table_metrics_history.table_id", "table_id = system.storage.auto_upgrade_operations_history.table_id", "table_id = system.lakeflow.zerobus_ingest.table_id"],
 "system.storage.auto_upgrade_operations_history": ["table_id = system.storage.table_metrics_history.table_id", "table_id = system.storage.predictive_optimization_operations_history.table_id", "operation_id = system.storage.predictive_optimization_operations_history.operation_id (same column name, check meaning before you join)"],
 "system.data_classification.results": ["catalog_name, schema_name, table_name = system.storage.table_metrics_history.catalog_name, schema_name, table_name"],
 "system.data_quality_monitoring.table_results": ["table_id = system.storage.table_metrics_history.table_id", "catalog_name, schema_name, table_name = system.storage.table_metrics_history.catalog_name, schema_name, table_name"],
 "system.alert.alerts": ["alert_id = system.alert.alert_evaluation_history.alert_id", "alert_id = system.billing.attributed_cost.usage_metadata.alert_id"],
 "system.alert.alert_evaluation_history": ["alert_id = system.alert.alerts.alert_id", "job_id = system.lakeflow.jobs.job_id"],
 "system.mlflow.experiments_latest": ["experiment_id = system.mlflow.runs_latest.experiment_id", "experiment_id = system.mlflow.run_metrics_history.experiment_id"],
 "system.mlflow.runs_latest": ["experiment_id = system.mlflow.experiments_latest.experiment_id", "run_id = system.mlflow.run_metrics_history.run_id"],
 "system.mlflow.run_metrics_history": ["run_id = system.mlflow.runs_latest.run_id", "experiment_id = system.mlflow.experiments_latest.experiment_id"],
 "system.serving.served_entities": ["served_entity_id = system.serving.endpoint_usage.served_entity_id", "endpoint_name = system.ai_gateway.usage.endpoint_name", "endpoint_id = system.billing.usage.usage_metadata.endpoint_id"],
 "system.serving.endpoint_usage": ["served_entity_id = system.serving.served_entities.served_entity_id"],
 "system.ai_gateway.usage": ["endpoint_name = system.serving.served_entities.endpoint_name"],
 "system.marketplace.listing_funnel_events": ["listing_id = system.marketplace.listing_access_events.listing_id"],
 "system.marketplace.listing_access_events": ["listing_id = system.marketplace.listing_funnel_events.listing_id"],
}
paths = sorted(set(docs) | set(here))
rows = []
for p in paths:
    d = docs.get(p)
    rows.append({
        "path": p,
        "records": d["records"] if d else "Not in the docs index (no description found)",
        "status": d["status"] if d else "Not listed",
        "in_docs_index": "yes" if d else "no",
        "exists_here": "yes" if p in here else "no",
        "rows_here": here.get(p, ""),
        "join_keys": " | ".join(J.get(p, [])) or "none documented",
    })
out = os.path.join(ROOT, "notes")
with open(os.path.join(out, "system-tables-map.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
json.dump(rows, open(os.path.join(out, "system-tables-map.json"), "w"), indent=1)
with open(os.path.join(out, "system-tables-map.md"), "w") as f:
    f.write("# System tables map\n\nEvery system table in the docs index (including the 10 Lakebase tables) and every table found in the probe. Descriptions and statuses are from the docs (`notes/facts.md`); 'no label' means the docs give no release status. Join keys are written as `this column = other table.column`, with dot paths for struct fields.\n\n")
    f.write("| Path | Records | Status | In docs index | Exists here (rows) | Join keys |\n|---|---|---|---|---|---|\n")
    for r in rows:
        keys = r["join_keys"].replace(" | ", "<br>")
        f.write(f"| `{r['path']}` | {r['records']} | {r['status']} | {r['in_docs_index']} | {r['exists_here']}{' (' + str(r['rows_here']) + ')' if r['rows_here'] != '' else ''} | {keys} |\n")
print(len(rows), "tables;", sum(r["exists_here"] == "yes" for r in rows), "exist here;", sum(r["in_docs_index"] == "yes" for r in rows), "in docs")
