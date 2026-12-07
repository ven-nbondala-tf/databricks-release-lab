-- Creates the schema and the summary tables if they do not exist yet. Safe to run on every refresh.
-- Parameters: :catalog, :schema
CREATE SCHEMA IF NOT EXISTS IDENTIFIER(:catalog || '.' || :schema);

CREATE TABLE IF NOT EXISTS IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_daily') (
  usage_date DATE,
  workspace_id STRING,
  billing_origin_product STRING,
  sku_name STRING,
  usage_unit STRING,
  compute_type STRING,
  object_type STRING,
  object_key STRING,
  run_as STRING,
  genie_surface STRING,
  genie_channel STRING,
  dbus DECIMAL(38, 12),
  free_dbus DECIMAL(38, 12),
  list_cost_usd DECIMAL(38, 12),
  usage_rows BIGINT,
  unpriced_rows BIGINT
) COMMENT 'Daily usage priced at list price. One row per day, workspace, product, SKU, object and identity.';

CREATE TABLE IF NOT EXISTS IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_tag') (
  usage_date DATE,
  workspace_id STRING,
  billing_origin_product STRING,
  tag_key STRING,
  tag_value STRING,
  dbus DECIMAL(38, 12),
  list_cost_usd DECIMAL(38, 12),
  usage_rows BIGINT
) COMMENT 'Daily usage priced at list price, one row per day, workspace, product and tag key and value. Usage with several tags appears once per tag, so add up one tag key at a time. Usage with no tags has tag_key (untagged).';

CREATE TABLE IF NOT EXISTS IDENTIFIER(:catalog || '.' || :schema || '.meta_refresh') (
  refresh_time TIMESTAMP,
  mode STRING,
  window_start DATE,
  table_name STRING,
  rows_written BIGINT,
  latest_usage_date DATE
) COMMENT 'One row per table per job run.';

CREATE TABLE IF NOT EXISTS IDENTIFIER(:catalog || '.' || :schema || '.dq_results') (
  refresh_time TIMESTAMP,
  mode STRING,
  check_name STRING,
  status STRING,
  details STRING
) COMMENT 'Data quality checks, one row per check per job run. A FAIL stops the job.';

CREATE TABLE IF NOT EXISTS IDENTIFIER(:catalog || '.' || :schema || '.fact_job_runs_daily') (
  usage_date DATE,
  workspace_id STRING,
  job_key STRING,
  run_id STRING,
  sku_name STRING,
  compute_type STRING,
  run_started INT,
  in_timeline BOOLEAN,
  run_type STRING,
  trigger_type STRING,
  result_state STRING,
  is_failed BOOLEAN,
  repair_count INT,
  is_repaired BOOLEAN,
  dbus DECIMAL(38, 12),
  list_cost_usd DECIMAL(38, 12),
  usage_rows BIGINT,
  unpriced_rows BIGINT
) COMMENT 'Job spend by usage day and run, plus one zero-spend row per run on its start day (run_started = 1). Sum run_started to count runs.';
