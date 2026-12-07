# System tables fact sheet (Azure Databricks docs)

Source base: https://learn.microsoft.com/en-us/azure/databricks
Fetched 2026-12-01 from learn.microsoft.com only. No blogs.
Index page: /admin/system-tables/ (last updated 2026-12-01).
Status column: "none stated" = the index and the table page show no Beta/Preview label, and the page does not say "generally available". Do not call these GA in the article unless you want to infer it.
Retention column is the "Free retention period" from the index. Configurable retention may change it (see section C).
Streaming column is the "Supports streaming" column of the index.
Page URL = base + the path shown.

## A. Table index per schema

### access (8 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.access.audit | Audit events from workspaces in the region | Public Preview | 395 days | Regional for workspace events, global for account events | Yes | event_time, event_date, workspace_id, service_name, action_name, user_identity, request_params, response, audit_level, identity_metadata, event_id | /admin/system-tables/audit-logs |
| system.access.clean_room_events | Clean room actions | Public Preview | 395 days | Regional | Yes | event_time, event_type, clean_room_name, central_clean_room_id, event_id | /admin/system-tables/clean-rooms |
| system.access.table_lineage | One record per read or write on a UC table or path | none stated | 395 days | Regional | Yes | source_table_full_name, target_table_full_name, source_type, target_type, entity_type, entity_id, entity_run_id, created_by, event_time, statement_id, entity_metadata | /admin/system-tables/lineage |
| system.access.column_lineage | One record per read or write on a UC column (no record when there is no source) | none stated | 395 days | Regional | Yes | source_table_full_name, source_column_name, target_table_full_name, target_column_name, source_type, target_type, entity_type, entity_id, created_by, event_time | /admin/system-tables/lineage |
| system.access.assistant_events | User messages sent to Genie Code (user-submitted only since May 7, 2026) | Public Preview | 395 days | Regional | No | event_id, event_time, event_date, initiated_by, user_agent, workspace_id | /admin/system-tables/assistant |
| system.access.inbound_network | Inbound access denied by an ingress policy | Public Preview | 395 days | Regional | Yes | event_id, event_time, request_path, source, authenticated_as, workspace_id | /admin/system-tables/network |
| system.access.outbound_network | Outbound internet access denied | Public Preview | 395 days | Regional | Yes | event_id, event_time, destination_type, destination, dns_event, storage_event, access_type, network_source_type | /admin/system-tables/network |
| system.access.workspaces_latest | Slow-changing metadata of all workspaces in the account | Public Preview | Indefinite | Global | No | workspace_id, workspace_name, workspace_url, create_time, status | /admin/system-tables/workspaces |

### billing (3 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.billing.usage | All billable usage in the account | none stated | Indefinite | Global | Yes | record_id, workspace_id, sku_name, usage_start_time, usage_end_time, usage_date, usage_unit, usage_quantity, usage_metadata, identity_metadata, custom_tags, record_type, billing_origin_product, product_features, usage_type, ingestion_date | /admin/system-tables/billing |
| system.billing.list_prices | Historical log of SKU prices, a row per price change | none stated | Indefinite | Global | No | price_start_time, price_end_time, sku_name, cloud, currency_code, usage_unit, pricing (default, promotional, effective_list) | /admin/system-tables/pricing |
| system.billing.attributed_cost | Estimated share of SQL warehouse usage per query | Beta | 395 days | Regional | No | record_id, usage_metadata, identity_metadata, start_time, end_time, usage_date, active_usage_quantity, active_usage_list_cost, granular_tags, usage_record_ids, sku_name, billing_origin_product | /admin/system-tables/attributed-cost |

### compute (7 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.compute.clusters | SCD history of compute configs (all-purpose, jobs, pipelines, pipeline maintenance) | none stated | Indefinite | Regional | Yes | cluster_id, cluster_name, owned_by, create_time, delete_time, driver_node_type, worker_node_type, worker_count, auto_termination_minutes, dbr_version, change_time, data_security_mode, policy_id, tags | /admin/system-tables/compute |
| system.compute.node_types | Currently available node types with hardware info | none stated | Indefinite | Regional | No | node_type, core_count, memory_mb, gpu_count | /admin/system-tables/compute |
| system.compute.node_timeline | Minute-level utilization per node (all-purpose and jobs compute) | none stated | 395 days | Regional | Yes | cluster_id, instance_id, start_time, end_time, driver, cpu_user_percent, cpu_system_percent, cpu_wait_percent, mem_used_percent, mem_swap_percent, network_sent_bytes, network_received_bytes, node_type | /admin/system-tables/compute |
| system.compute.instance_events | State transitions of classic compute instances | Public Preview | 395 days | Regional | Yes | instance_id, event_time, event_type, state, instance_pool_id, cluster_id, node_type, availability_type | /admin/system-tables/compute |
| system.compute.instance_pools | SCD history of instance pool configs | Public Preview | 395 days | Regional | Yes | instance_pool_id, instance_pool_name, change_time, create_time, delete_time, node_type, min_idle_instances, max_capacity | /admin/system-tables/compute |
| system.compute.warehouse_events | SQL warehouse start, stop, running, scale up and down | none stated | 395 days | Regional | Yes | warehouse_id, event_type, cluster_count, event_time, workspace_id | /admin/system-tables/warehouse-events |
| system.compute.warehouses | SCD history of SQL warehouse configs | none stated | 395 days | Regional | Yes | warehouse_id, warehouse_name, warehouse_type, warehouse_channel, warehouse_size, min_clusters, max_clusters, auto_stop_minutes, tags, change_time, delete_time | /admin/system-tables/warehouses |

### lakeflow (8 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.lakeflow.jobs | All jobs created in the account (SCD2) | none stated | 395 days (latest row per job is kept even if older) | Regional | Yes | job_id, name, creator_user_name, run_as_user_name, change_time, delete_time, create_time, tags, trigger_type, paused | /admin/system-tables/jobs |
| system.lakeflow.job_tasks | All job tasks (SCD2) | none stated | 395 days (latest row per task kept) | Regional | Yes | job_id, task_key, depends_on_keys, change_time, delete_time | /admin/system-tables/jobs |
| system.lakeflow.job_run_timeline | Start and end times of job runs | none stated | 395 days | Regional | Yes | job_id, run_id, period_start_time, period_end_time, trigger_type, run_type, result_state, termination_code, termination_type, compute_ids, compute, run_duration_seconds, queue_duration_seconds | /admin/system-tables/jobs |
| system.lakeflow.job_task_run_timeline | Start and end times and compute for task runs | none stated | 395 days | Regional | Yes | job_id, run_id, job_run_id, parent_run_id, task_key, period_start_time, period_end_time, result_state, termination_code, compute, execution_duration_seconds | /admin/system-tables/jobs |
| system.lakeflow.pipelines | All pipelines created in the account | none stated | Indefinite | Regional | Yes | pipeline_id, pipeline_type, name, created_by, run_as, settings, change_time, delete_time, create_time | /admin/system-tables/jobs |
| system.lakeflow.pipeline_update_timeline | Start and end times and compute for pipeline updates | none stated | 395 days | Regional | Yes | pipeline_id, update_id, update_type, trigger_type, result_state, compute, period_start_time, period_end_time, refresh_selection | /admin/system-tables/jobs |
| system.lakeflow.zerobus_stream | Stream events from Zerobus Ingest | Beta | 395 days | Regional | Yes | stream_id, event_time, producer_id, opened_time, closed_time, table_id, table_name, protocol, data_format, errors | /admin/system-tables/zerobus-ingest |
| system.lakeflow.zerobus_ingest | Records ingested with Zerobus Ingest | Beta | 395 days | Regional | Yes | stream_id, commit_version, table_id, table_name, commit_time, committed_bytes, committed_records, errors | /admin/system-tables/zerobus-ingest |

### lakeflow_pipeline_events_preview (1 table)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.lakeflow_pipeline_events_preview.pipeline_events | Pipeline event log entries (lifecycle, flow progress, data quality, errors). Page: moves to system.lakeflow.pipeline_events at GA | Beta | 395 days | Regional | Yes | pipeline_id, update_id, pipeline_event_id, event_type, origin, message, level, maturity_level, error, details, event_time | /admin/system-tables/pipeline-events |

### query (1 table)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.query.history | Queries on SQL warehouses, serverless notebooks and jobs (index text); page also names Lakeflow pipelines | none stated | 395 days | Regional | No | statement_id, session_id, execution_status, compute, executed_by, executed_by_user_id, statement_text, statement_type, error_message, total_duration_ms, execution_duration_ms, compilation_duration_ms, waiting_for_compute_duration_ms, start_time, end_time, update_time, read_rows, read_bytes, produced_rows, written_bytes, from_result_cache, query_source, query_tags, executed_as | /admin/system-tables/query-history |

### storage (3 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.storage.table_metrics_history | Daily storage size of UC managed tables, MVs, streaming tables | Generally available per Nov 25, 2026 release note; index and page show no label | 13 months | Regional | No | snapshot_date, table_id, catalog_name, schema_name, table_name, table_type, active_bytes, active_files, vacuumable_bytes, time_travel_bytes, record_generation_time | /admin/system-tables/table-metrics-history |
| system.storage.predictive_optimization_operations_history | Operation history of predictive optimization | Public Preview | 395 days | Regional | No | start_time, end_time, catalog_name, schema_name, table_id, table_name, operation_type, operation_id, operation_status, operation_metrics, usage_unit, usage_quantity | /admin/system-tables/predictive-optimization |
| system.storage.auto_upgrade_operations_history | Feature enablement by automatic upgrades on UC managed tables | Public Preview | 395 days | Regional | No | catalog_name, schema_name, table_name, table_id, feature_name, operation_id, operation, operation_result, start_time, end_time | /admin/system-tables/automatic-upgrades |

### alert (2 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.alert.alerts | SCD of alert configuration | none stated | 395 days | Regional | No | alert_id, display_name, owned_by, schedule, evaluation_comparison_operator, evaluation_threshold, change_time, create_time, delete_time | /admin/system-tables/alerts |
| system.alert.alert_evaluation_history | One row per alert evaluation | none stated | 395 days | Regional | No | alert_id, job_id, alert_run_id, evaluated_state, error_code, notified_subscriptions, failed_subscriptions, start_time, end_time | /admin/system-tables/alerts |

### ai_gateway (2 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.ai_gateway.usage | Unity Gateway requests: tokens, latency, routing | Public Preview | 395 days | Global (index) | Yes | request_id, service_type, service_name, endpoint_name, event_time, latency_ms, requester, input_tokens, output_tokens, total_tokens, status_code, routing_information, mcp_metadata, session_metadata | /ai-gateway/usage-tracking |
| system.ai_gateway.external_model_spend | Estimated USD spend for external models, hourly | Beta | 395 days | Regional | No | record_id, usage_date, usage_start_time, usage_end_time, usage_metadata, custom_tags, usage_unit, usage_quantity, pricing_metadata, identity_metadata | /ai-gateway/cost-observability |

### serving (2 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.serving.served_entities | SCD metadata for served entities per endpoint | Public Preview | 395 days | Regional | Yes | served_entity_id, endpoint_name, endpoint_id, entity_type, entity_name, entity_version, task, change_time, endpoint_delete_time | /ai-gateway/configure-ai-gateway-endpoints (usage-schema anchor) |
| system.serving.endpoint_usage | Token counts per serving request; needs usage tracking enabled on the endpoint | Public Preview | 395 days | Regional | Yes | databricks_request_id, client_request_id, requester, status_code, request_time, input_token_count, output_token_count, usage_context, served_entity_id | /ai-gateway/configure-ai-gateway-endpoints |

### marketplace (2 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.marketplace.listing_funnel_events | Consumer impressions and funnel data | Public Preview | 395 days | Regional | Yes | listing_id, listing_name, event_type, event_time, event_date, consumer_cloud, consumer_region | /admin/system-tables/marketplace |
| system.marketplace.listing_access_events | Consumer info for request-data and get-data events | Public Preview | 395 days | Regional | Yes | listing_id, listing_name, consumer_email, consumer_name, consumer_company, event_type, event_time | /admin/system-tables/marketplace |

### mlflow (3 tables)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.mlflow.experiments_latest | One row per experiment | Public Preview | 395 days | Regional | Yes | experiment_id, name, create_time, update_time, delete_time, workspace_id | /admin/system-tables/mlflow |
| system.mlflow.runs_latest | One row per run, params, tags, aggregated metrics | Public Preview | 395 days | Regional | Yes | run_id, experiment_id, run_name, status, start_time, end_time, params, tags, aggregated_metrics | /admin/system-tables/mlflow |
| system.mlflow.run_metrics_history | Time series of metrics logged on runs | Public Preview | 395 days | Regional | Yes | run_id, experiment_id, metric_name, metric_time, metric_step, metric_value, insert_time | /admin/system-tables/mlflow |

### sharing (1 table)
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.sharing.materialization_history | Data materializations from view sharing, MVs, streaming tables via OpenSharing | Index shows no label; page banner says Public Preview | 395 days | Regional (workspace-level events) | Yes | sharing_materialization_id, workspace_id, recipient_name, provider_name, share_name, schema_name, table_name, created_at | /admin/system-tables/materialization |

### Other single-table schemas (counted per schema)
data_classification (1), data_quality_monitoring (1), tags (1), replication (1), lakebase (10 tables).
| Path | Records | Status | Retention | Scope | Stream | Key columns | Page |
|---|---|---|---|---|---|---|---|
| system.data_classification.results | Column-level detections of sensitive data classes | Public Preview (index); page has no banner | 395 days | Regional | No | catalog_name, schema_name, table_name, column_name, class_tag, confidence, frequency, first_detected_time, latest_detected_time | /admin/system-tables/data-classification |
| system.data_quality_monitoring.table_results | Freshness and completeness check results, incidents | none stated | 395 days | Regional | No | event_time, catalog_name, schema_name, table_name, table_id, status, freshness, completeness | /admin/system-tables/data-quality-monitoring |
| system.tags.governed_tags | Governed tag definitions in the account | Beta | Indefinite | Global | No | account_id, id, tag_key, deleted_at, change_time | /admin/system-tables/governed-tags |
| system.replication.states | Replication status for managed disaster recovery (gated, apply via account team) | none stated | 395 days | Global | Yes | event_id, event_time, failover_group_name, replication_state, errors, replication_lag_ms, effective_primary_region, managed_assets | /admin/system-tables/replication |
| system.lakebase.* (10 tables: active_session_history, wait_event_counters, plan_history, pg_stat_statements_counters, ddl_history, database_counters, database_gauges, compute_counters, compute_gauges, postgres_logs) | Lakebase Postgres observability telemetry | Beta | 7 days | Regional | No | NOT FOUND per table (page lists table names and descriptions only) | /admin/system-tables/lakebase |

### Counts per schema
access 8, billing 3, compute 7, lakeflow 8, lakeflow_pipeline_events_preview 1, query 1, storage 3, alert 2, ai_gateway 2, serving 2, marketplace 2, mlflow 3, sharing 1, data_classification 1, data_quality_monitoring 1, tags 1, replication 1, lakebase 10 (one index row, 10 tables on its page). Total 57 tables (47 index rows).
Also on the index: system.information_schema works differently (not a system table row); system.operational_data and system.lineage are deprecated and empty; system.__internal_logging is visible to account admins, cannot be enabled, not for customer use; other tables in the account are Private Preview and empty by default.

## B. Access (URL: /admin/system-tables/ , sections "Grant access to system tables", "Enable system tables")
- Exact: "Access to system tables is governed by Unity Catalog. Users with both the account admin and metastore admin roles have access to system tables by default. To allow other users to query system tables, the admin must grant users the following permissions: USE CATALOG on the system catalog, USE SCHEMA on the system schemas, and SELECT on the system schemas."
- Exact: "System tables are read-only and cannot be modified."
- Exact: "If your account was created after November 9, 2023, you might not have a metastore admin by default."
- Enable: "you need to have at least one Unity Catalog-enabled workspace in your account to enable your account's system tables." Tables can only be accessed from a Unity Catalog-enabled workspace. The metastore must be on Unity Catalog Privilege Model Version 1.0.
- Who can enable schemas (the per-schema enable step): NOT FOUND on the index page. Only per-table statements found: materialization_history, "An account admin must enable the materialization_history schema" in the account console, Previews, "Sharing Materialization History System Table" (/admin/system-tables/materialization). Lineage page says "the schemas must be enabled in your system catalog" with no who. Lakebase needs a workspace admin to turn on previews (/admin/system-tables/lakebase).
- Account admin steps: NOT FOUND beyond the above and retention (section D). Index also says you may need network access to the system tables Blob storage endpoint.
- Per-page access wording varies, see Open questions.
  - alerts, ai_gateway.usage: "both account admin and metastore admin" by default.
  - mlflow: "By default, only account admins have access to system schemas ... an account admin must grant them the USE and SELECT permissions on the system.mlflow schema."
  - pipeline_events: "both a metastore admin and an account admin, or USE and SELECT on the system schemas."
  - zerobus: "both a metastore admin and a workspace admin, or USE and SELECT on the system schemas."
  - data_quality_monitoring: "Only account admins can access this table, and they must grant access to others as needed."
  - query.history and audit: statement_text and some request_params are masked except for account admins and members of databricks_pii_access.
  - lakebase: "Users with both the account admin and metastore admin roles can read the system.lakebase tables."

## C. Free to query (URL: /admin/system-tables/)
- Exact: "System tables are free to use. You are charged for the compute used to query them. If you retain system table data for more than 395 days, you also incur Databricks storage charges."
- Exception noted on another page: system.ai_gateway.usage: "Usage tracking is a billed Unity Gateway feature. Azure Databricks charges for the usage that it logs to the system.ai_gateway.usage table." (/ai-gateway/usage-tracking)
- table_metrics_history: serverless jobs that compute storage metrics are covered by Databricks, "you aren't charged for them" (/admin/system-tables/table-metrics-history).

## D. Configurable retention
- Nov 18, 2026 release note, title "Configurable retention for system tables is generally available". URL: /release-notes/product/2026/november
- Exact text: "Account admins can set an account-wide retention period from 30 to 3,650 days for supported system tables. The first 395 days of retention are free. Data retained for more than 395 days incurs Databricks storage charges."
- Details from /admin/system-tables/ ("Configure system table data retention"):
  - Who: account admin. "You must be an account admin to configure system table retention."
  - Range: 30 to 3,650 days. Default 395.
  - "The first 395 days of retention are free. Data retained for more than 395 days incurs storage charges, measured in DSUs." Pricing link: https://www.databricks.com/product/pricing/managed-services
  - "Setting a retention period of 395 days or fewer does not reduce storage costs below the free default."
  - UI: account console (https://accounts.azuredatabricks.net) sidebar Settings, Account settings tab, "System Tables data retention (days)", Save.
  - API: Account Settings API, setting name st_retention. GET and PATCH /api/2.1/accounts/{account_id}/settings/st_retention, body {"integer_val":{"value":400},"name":"st_retention"}; needs account ID and account admin PAT or OAuth token. Unset returns default 395.
  - Covered: "all system tables except tables with an indefinite retention period and tables in the system.data_classification, system.data_quality_monitoring, and system.lakebase schemas."
  - Increase applies immediately. Decrease: waits seven days before applying. Records past retention are typically deleted within one week.
  - Increasing does not backfill history. No guarantee of recovery after disaster.
- Table metrics history retention is 13 months on its page and index (not 395 days). Whether the configurable setting covers it: NOT FOUND (it has a fixed non-indefinite value, so by the "all except indefinite" rule it appears covered, but the docs do not say it).

## E. Streaming (URL: /admin/system-tables/ , "Considerations for streaming system tables")
- "Azure Databricks uses OpenSharing to share system table data with customers."
- "To stream from system tables, you must use Databricks Runtime 16.4 and above. To stream the change data feed (CDF) using the readChangeFeed option, you must use Databricks Runtime 17.3 and above."
- "If you are using streaming with system tables, set the skipChangeCommits option to true. This ensures the streaming job is not disrupted by deletes in the system tables."
- "Trigger.AvailableNow is supported on Databricks Runtime 18.0 and above. The query captures the system table's current version when it starts, processes all available data in one or more micro-batches, and then stops. On Databricks Runtime 17.3 and below, Trigger.AvailableNow is converted to Trigger.Once, which processes a single micro-batch per run."
- "System tables use the default 7 days retention for VACUUM ..., meaning your streaming query might break if it lags behind by more than 7 days."
- Example: spark.readStream.option("skipChangeCommits", "true").table("system.billing.usage")
- Known issues: new columns may be added at any time; new fields in struct columns; no real-time monitoring; non-selective queries fail with "System Table query returned too much data. Please repeat query with more selective predicates."
- table_metrics_history: index says streaming "No".

## F. table_metrics_history (URL: /admin/system-tables/table-metrics-history, last updated 2026-11-25)
- Path: system.storage.table_metrics_history.
- Nov 25, 2026 release note (/release-notes/product/2026/november), title "Table metrics history system table is now generally available". Exact: "The table metrics history system table (system.storage.table_metrics_history) is now generally available. Use it to track the daily storage size of your Unity Catalog managed tables, attribute storage costs, and find tables to clean up."
- Intro: "records the storage size of your Unity Catalog managed tables every day ... active, vacuumable, and time-travel storage metrics with a file count for each. A total storage size column is also available for accounts enrolled in the Private Preview for total storage metrics."
- Coverage: "records metrics for Unity Catalog managed tables, materialized views, and streaming tables. It doesn't include foreign tables or Hive metastore tables." External tables and Delta-only: NOT FOUND stated explicitly (page says "managed"; table_type values MANAGED_TABLE, MATERIALIZED_VIEW, STREAMING_TABLE). Shallow clones: active_bytes is 0 (clone_details struct).
- Requirements: serverless compute (Databricks bears the cost). If serverless is off or unavailable, storage columns are NULL. Not available in Azure China regions. Size cannot be computed if metadata files (transaction log) are in an archive tier such as Azure Archive.
- Update timing: "By default, it runs one collection cycle per day." Each cycle adds a row for every table even if unchanged. "Each row reflects the table's state as of a point during that day." Latency or hour of delivery: NOT FOUND (example record_generation_time 04:00 only an example). Service principal "Table Summary Metrics Collection Principal" appears in audit logs.
- Retention: "Records remain available for 13 months." Index also says 13 months. Dropped table row removed after its undrop window plus 14 days.
- Last access or last read info: NOT FOUND. No column on this table (checked all system table pages fetched, no last access or last read column). Closest sources: system.access.table_lineage / column_lineage (read events, event_time, 395 days), audit action generateTemporaryTableCredential (unityCatalog, "determine who queried"), query.history. These are my pointers, not statements about last access.
- Columns (name, type, meaning):
  - snapshot_date, date: date the metrics correspond to (snapshot, not delivery)
  - account_id, string: account ID
  - metastore_id, string: metastore ID
  - table_id, string: table ID
  - catalog_name, string
  - schema_name, string
  - table_name, string
  - table_type, string: MANAGED_TABLE, MATERIALIZED_VIEW, STREAMING_TABLE
  - clone_details, struct: shallow clone type and source parent_id
  - table_owner, string
  - active_bytes, bigint: size of latest version, excludes time-travel and vacuumable; for MV and streaming table includes view and backing table
  - active_files, bigint: unique active files in latest snapshot
  - table_creation_time, timestamp
  - table_dropped_time, timestamp
  - predictive_optimization_enabled, boolean
  - record_generation_time, timestamp: when the record was generated
  - total_bytes, bigint: NULL unless in the Private Preview for total storage metrics
  - total_files, bigint: same
  - vacuumable_bytes, bigint: data past retention that VACUUM can reclaim; can be nonzero with PO on
  - vacuumable_files, bigint
  - time_travel_bytes, bigint: historical data kept for time travel
  - time_travel_files, bigint
  - metric_type, string: ESTIMATED or CALCULATED, NULL unless in the preview
- NULL causes: collection in progress, collection error or timeout, storage unreachable (network, Private Link, permissions), serverless disabled, table outside scope, not in Private Preview (total_* and metric_type only). Identity columns still populate.
- Limits listed: Azure China regions; archived metadata; serverless required.
- Related: ANALYZE TABLE ... COMPUTE STORAGE METRICS (/sql/language-manual/sql-ref-syntax-aux-analyze-compute-storage-metrics).
- Page example queries: largest tables, size over time, most time-travel data, most reclaimable storage, storage per catalog.

## G. predictive_optimization_operations_history (URL: /admin/system-tables/predictive-optimization)
- Status: Public Preview. Region must support predictive optimization. Records typically available within 12 hours. Retention 395 days, regional, no streaming (index).
- Columns: account_id, workspace_id, start_time, end_time, metastore_name, metastore_id, catalog_name, schema_name, table_id, table_name, operation_type, operation_id, operation_status, operation_metrics (map), usage_unit, usage_quantity.
- usage_unit is ESTIMATED_DBU because DBUs are approximated when several operations share a cluster; total DBUs on the cluster are accurate.
- operation_type values: COMPACTION, VACUUM, ANALYZE, CLUSTERING, AUTO_CLUSTERING_COLUMN_SELECTION, DATA_SKIPPING_COLUMN_SELECTION, COMPATIBILITY_MODE_REFRESH, DELETE, PURGE, REFRESH_INDEX.
- operation_status: SUCCESSFUL and others (page lists more, not copied here).

## H. billing.usage and list_prices
- billing.usage (/admin/system-tables/billing): records "typically available within 12 hours" (ORIGINAL records only). Corrections use record_type ORIGINAL, RETRACTION (negative quantity), RESTATEMENT. usage_metadata fields include cluster_id, job_id, warehouse_id, job_run_id, notebook_id, dlt_pipeline_id, endpoint_name, usage_policy_id. identity_metadata: run_as, owned_by, created_by. Last updated 2026-11-20. Retention Indefinite, Global.
- billing.list_prices (/admin/system-tables/pricing, last updated 2025-02-05): columns price_start_time, price_end_time, account_id, sku_name, cloud, currency_code, usage_unit, pricing. pricing keys: default (single price for long-term estimates), promotional, effective_list ("the effective list price used for calculating the cost"). Table has "only records for times when the SKU price changes".
- "List prices are not invoices" note: NOT FOUND on /admin/system-tables/pricing, /admin/system-tables/billing, /admin/usage/system-tables. Nearest wording: usage page says the list_prices table lets you "view the listing cost of certain usage", and an add-on estimate query "might differ slightly from the actual monetization" (/admin/usage/system-tables). Do not quote a not-invoice sentence from Azure docs.

## I. Audit log (URL: /admin/system-tables/audit-logs and /admin/account-settings/audit-logs, updated 2026-11-30)
- audit columns: account_id, workspace_id, version, event_time, event_date, source_ip_address, user_agent, session_id, user_identity, service_name, action_name, request_id, request_params, response, audit_level, event_id, identity_metadata.
- Account-level events record workspace_id as 0. Deleting a workspace removes its audit events older than 14 days. Filter on event_date for performance.
- Permission-change events (from the diagnostic log reference):
  - service_name unityCatalog, action_name updatePermissions: "User updates permissions on a securable object." request_params: securable_type, changes, securable_full_name, workspace_id, metastore_id. Unity Catalog events are logged at account level so workspace_id is 0; originating workspace in request_params.workspace_id. This service is unavailable through Azure diagnostic settings; enable the audit system table.
  - service_name unityCatalog also: generateTemporaryTableCredential ("determine who queried"), createCatalog, updateCatalog.
  - service_name sqlPermissions (legacy Hive metastore table ACLs, workspace level): grantPermission, revokePermission, denyPermission, changeSecurableOwner, createSecurable, requestPermissions, showPermissions, removeAllPermissions, renameSecurable.
  - ACL changes on other objects: jobs changeJobAcl and resetJobAcl; clusters changeClusterAcl; clusterPolicies changeClusterPolicyAcl; instancePools changeInstancePoolAcl; deltaPipelines changePipelineAcls; SQL warehouses changeEndpointAcls; accounts changeDbTokenAcl, setAdmin, removeAdmin (service accounts); legacy workspace ACL changeDatabricksWorkspaceAcl (accounts).
- Other service names seen: accounts, groups, clusters, jobs, dashboards, alerts, dataSharing, lineageTracking (lineage API reads), clean-room, disasterRecovery.
- "Azure Databricks retains a copy of audit logs for up to 1 year for security and fraud analysis purposes" (diagnostic log reference note). Index says system.access.audit 395 days.

## J. Other details requested
- Lineage (/admin/system-tables/lineage): retention rolling 395 days; "lineage history beyond ... use Catalog Explorer or the lineage API, which indefinitely retain lineage captured after September 1, 2024." Both tables are a subset; records only when lineage can be inferred. Read-only: source_type not null and target_type null. Write-only: target_type not null and source_type null. entity_metadata includes job_info (job_id, job_run_id), dashboard_id, notebook_id.
- query.history: records typically within one hour; statement_text returns <REDACTED> unless account admin or databricks_pii_access; admins only by default, share via dynamic view; dedicated access mode needs DBR 15.4 LTS+ and serverless enabled.
- compute records typically available within one hour (not node_types). Nodes under 10 minutes might not appear in node_timeline. Compute tables exclude serverless and SQL warehouses.
- lakeflow tables records within one hour. job_run_timeline compute and job_task_run_timeline compute exclude nothing stated.
- warehouse_events event types: SCALED_UP, SCALED_DOWN, STOPPING, RUNNING, STARTING, STOPPED. Records within one hour.
- Replication records within three hours. Attributed cost within 24 hours.

## K. Open questions
1. Per-schema enable step and who may do it: NOT FOUND on the index page. Only materialization_history (account admin, account console Previews) and lakebase (workspace admin, Previews) are stated.
2. List prices are not invoices: NOT FOUND in Azure docs fetched.
3. Last access or last read info in table_metrics_history: NOT FOUND, no such column.
4. Table metrics history: update latency (hour of day), external tables, Delta-only: NOT FOUND. Whether configurable retention covers its 13 months: NOT FOUND.
5. Status wording: many tables (billing.usage, list_prices, lineage, jobs, compute, query.history, alerts, data quality) have no status label on the index or page. Do not claim GA for these without a source.
6. Per-column details for the 10 system.lakebase tables: NOT FOUND (page lists names and descriptions only).
7. The audit log page has no sample queries now; use the diagnostic log reference for action names.

## L. Disagreements between pages
1. Retention of table metrics: index and page both say 13 months, but the Nov 18 retention text and the index's configurable-retention section speak of 395 days and "free first 395 days". Not a direct conflict, but 13 months is not 395 days (about 395 days equals 13 months).
2. Free to query vs billed: /admin/system-tables/ says system tables are free (only compute and over-395-day storage charged). /ai-gateway/usage-tracking says system.ai_gateway.usage usage tracking "is a billed Unity Gateway feature."
3. Who may access by default: index "account admin and metastore admin"; mlflow page "only account admins"; data_quality_monitoring "Only account admins"; pipeline_events "metastore admin and an account admin"; zerobus "metastore admin and a workspace admin".
4. Status label: sharing.materialization_history shows no label on the index but "Public Preview" on its page. data_classification.results shows Public Preview on the index but no banner on its page. table_metrics_history shows no label on the index or page but the Nov 25 release note says generally available.
5. Storage charge unit: index says storage charges "measured in DSUs"; the Nov 18 release note says "Databricks storage charges".
6. query.history scope: index says SQL warehouses plus serverless notebooks and jobs; the page also names Lakeflow pipelines (serverless or classic).
7. Index shows retention for configurable range "30 to 3,650 days" and all pages agree; no conflict found there.
8. lakebase: 7 days retention on both the index and page; excluded from configurable retention (consistent).
