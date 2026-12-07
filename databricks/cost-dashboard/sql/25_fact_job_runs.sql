-- Rebuilds the refresh window of fact_job_runs_daily with REPLACE WHERE on usage_date.
-- One row per usage day, workspace, job, run, SKU and compute type carries the spend (run_started = 0).
-- One extra row per run on its start day carries the run attributes and run_started = 1, so SUM(run_started) counts runs.
-- Spend uses the same list-price join as fact_spend_daily, so job spend here equals fact_spend_daily for object_type JOB.
-- Run state comes from the final row of the run in system.lakeflow.job_run_timeline (result_state is filled only there).
-- Repairs: the docs do not describe how a repair is recorded. A run is treated as repaired when it has more than one row with a
-- result_state (the pattern in the docs example for retried runs). repair_count = such rows minus 1.
-- Timeline rows are read from 14 days before the window so that runs started just before it keep their start date and state.
-- Parameters: :catalog, :schema, :mode ('backfill' or 'incremental')
INSERT INTO IDENTIFIER(:catalog || '.' || :schema || '.fact_job_runs_daily')
REPLACE WHERE usage_date >= (CASE WHEN :mode = 'backfill' THEN add_months(trunc(current_date(), 'MM'), -12) ELSE date_sub(current_date(), 7) END)
WITH win AS (
  SELECT CASE WHEN :mode = 'backfill' THEN add_months(trunc(current_date(), 'MM'), -12) ELSE date_sub(current_date(), 7) END AS start_date
),
runs AS (
  SELECT
    workspace_id,
    run_id,
    max(job_id) AS job_id,
    min(CAST(period_start_time AS DATE)) AS start_date,
    max(run_type) AS run_type,
    max(trigger_type) AS trigger_type,
    max_by(result_state, period_end_time) FILTER (WHERE result_state IS NOT NULL) AS result_state,
    greatest(count(result_state) - 1, 0) AS repair_count
  FROM system.lakeflow.job_run_timeline
  WHERE period_start_time >= (SELECT date_sub(start_date, 14) FROM win)
  GROUP BY workspace_id, run_id
),
priced AS (
  SELECT
    u.usage_date,
    coalesce(u.workspace_id, '(account)') AS workspace_id,
    concat(coalesce(u.workspace_id, '(account)'), ':', u.usage_metadata.job_id) AS job_key,
    u.usage_metadata.job_run_id AS run_id,
    u.sku_name,
    CASE WHEN u.product_features.is_serverless = true THEN 'Serverless' WHEN u.product_features.is_serverless = false THEN 'Classic'
         WHEN u.sku_name LIKE '%SERVERLESS%' THEN 'Serverless' ELSE 'Not applicable' END AS compute_type,
    u.usage_quantity,
    p.pricing.effective_list.default AS unit_price
  FROM system.billing.usage u
  LEFT JOIN system.billing.list_prices p
    ON  p.sku_name = u.sku_name AND p.cloud = u.cloud AND p.usage_unit = u.usage_unit AND p.currency_code = 'USD'
    AND u.usage_end_time >= p.price_start_time AND (p.price_end_time IS NULL OR u.usage_end_time < p.price_end_time)
  WHERE u.usage_date >= (SELECT start_date FROM win)
    AND u.usage_metadata.job_id IS NOT NULL
),
spend AS (
  SELECT usage_date, workspace_id, job_key, run_id, sku_name, compute_type,
         sum(usage_quantity) AS dbus,
         CASE WHEN count_if(unit_price IS NOT NULL) = 0 THEN NULL ELSE sum(usage_quantity * unit_price) END AS list_cost_usd,
         count(*) AS usage_rows,
         count_if(unit_price IS NULL) AS unpriced_rows
  FROM priced
  GROUP BY usage_date, workspace_id, job_key, run_id, sku_name, compute_type
),
run_compute AS (
  SELECT workspace_id, run_id,
         CASE WHEN count(DISTINCT compute_type) > 1 THEN 'Mixed' ELSE min(compute_type) END AS compute_type
  FROM priced WHERE run_id IS NOT NULL GROUP BY workspace_id, run_id
)
SELECT s.usage_date, s.workspace_id, s.job_key, s.run_id, s.sku_name, s.compute_type,
       0 AS run_started,
       r.run_id IS NOT NULL AS in_timeline,
       r.run_type, r.trigger_type,
       CASE WHEN r.run_id IS NULL THEN NULL ELSE coalesce(r.result_state, 'Not finished') END AS result_state,
       coalesce(r.result_state IN ('FAILED', 'ERROR', 'TIMED_OUT'), false) AS is_failed,
       coalesce(r.repair_count, 0) AS repair_count,
       coalesce(r.repair_count, 0) > 0 AS is_repaired,
       s.dbus, s.list_cost_usd, s.usage_rows, s.unpriced_rows
FROM spend s
LEFT JOIN runs r ON r.workspace_id = s.workspace_id AND r.run_id = s.run_id
UNION ALL
SELECT r.start_date, r.workspace_id, concat(r.workspace_id, ':', r.job_id), r.run_id, CAST(NULL AS STRING), coalesce(c.compute_type, 'No usage'),
       1, true, r.run_type, r.trigger_type, coalesce(r.result_state, 'Not finished'),
       coalesce(r.result_state IN ('FAILED', 'ERROR', 'TIMED_OUT'), false), r.repair_count, r.repair_count > 0,
       CAST(NULL AS DECIMAL(38, 12)), CAST(NULL AS DECIMAL(38, 12)), CAST(0 AS BIGINT), CAST(0 AS BIGINT)
FROM runs r
LEFT JOIN run_compute c ON c.workspace_id = r.workspace_id AND c.run_id = r.run_id
WHERE r.start_date >= (SELECT start_date FROM win) AND r.run_type = 'JOB_RUN';
