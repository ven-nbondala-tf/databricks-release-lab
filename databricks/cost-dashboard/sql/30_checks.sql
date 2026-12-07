-- Writes one row per check to dq_results. Status is PASS, FAIL or INFO. The next task fails the job on any FAIL.
-- Parameters: :catalog, :schema, :mode
INSERT INTO IDENTIFIER(:catalog || '.' || :schema || '.dq_results')
WITH win AS (
  SELECT CASE WHEN :mode = 'backfill' THEN add_months(trunc(current_date(), 'MM'), -12) ELSE date_sub(current_date(), 7) END AS start_date
),
f AS (SELECT * FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_daily') WHERE usage_date >= (SELECT start_date FROM win)),
-- Independent recompute straight from the system tables: the price is the effective list price in force at usage_end_time.
direct AS (
  SELECT
    u.usage_date,
    u.billing_origin_product AS product,
    u.usage_quantity AS qty,
    u.custom_tags AS tags,
    CASE WHEN u.sku_name = 'GENIE_FREE_USAGE' THEN NULL
         ELSE u.usage_quantity * try_variant_get(to_variant_object(p.pricing), '$.effective_list.default', 'decimal(38,18)') END AS cost
  FROM system.billing.usage u
  LEFT JOIN system.billing.list_prices p
    ON p.sku_name = u.sku_name AND p.cloud = u.cloud AND p.usage_unit = u.usage_unit AND p.currency_code = 'USD'
   AND u.usage_end_time BETWEEN p.price_start_time AND coalesce(p.price_end_time, TIMESTAMP '9999-01-01')
   AND u.usage_end_time <> coalesce(p.price_end_time, TIMESTAMP '9999-01-01')
  WHERE u.usage_date >= (SELECT start_date FROM win)
),
ft AS (SELECT * FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_tag') WHERE usage_date >= (SELECT start_date FROM win)),
jr AS (SELECT * FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_job_runs_daily') WHERE usage_date >= (SELECT start_date FROM win)),
jr_recon AS (
  SELECT (SELECT round(sum(list_cost_usd), 2) FROM jr) AS jr_cost, (SELECT round(sum(list_cost_usd), 2) FROM f WHERE object_type = 'JOB') AS f_cost,
         (SELECT sum(dbus) FROM jr) AS jr_dbus, (SELECT sum(dbus) FROM f WHERE object_type = 'JOB') AS f_dbus
),
recon_total AS (
  SELECT (SELECT round(sum(list_cost_usd), 2) FROM f) AS fact_cost, (SELECT round(sum(cost), 2) FROM direct) AS direct_cost,
         (SELECT sum(dbus) FROM f) AS fact_dbus, (SELECT sum(qty) FROM direct) AS direct_dbus
),
recon_product AS (
  SELECT coalesce(a.product, b.product) AS product, a.c AS fact_cost, b.c AS direct_cost
  FROM (SELECT billing_origin_product AS product, round(sum(list_cost_usd), 2) AS c FROM f GROUP BY 1) a
  FULL OUTER JOIN (SELECT product, round(sum(cost), 2) AS c FROM direct GROUP BY 1) b ON a.product = b.product
),
dims AS (
  SELECT 'dim_workspace' AS t, count(*) AS n, count(DISTINCT workspace_key) AS k FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_workspace')
  UNION ALL SELECT 'dim_job', count(*), count(DISTINCT job_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_job')
  UNION ALL SELECT 'dim_pipeline', count(*), count(DISTINCT pipeline_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_pipeline')
  UNION ALL SELECT 'dim_cluster', count(*), count(DISTINCT cluster_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_cluster')
  UNION ALL SELECT 'dim_warehouse', count(*), count(DISTINCT warehouse_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_warehouse')
  UNION ALL SELECT 'dim_notebook', count(*), count(DISTINCT notebook_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_notebook')
  UNION ALL SELECT 'dim_endpoint', count(*), count(DISTINCT endpoint_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_endpoint')
  UNION ALL SELECT 'dim_app', count(*), count(DISTINCT app_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_app')
  UNION ALL SELECT 'dim_identity', count(*), count(DISTINCT identity_key) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_identity')
  UNION ALL SELECT 'dim_date', count(*), count(DISTINCT date) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_date')
),
orphans AS (
  SELECT 'JOB' AS object_type, count(DISTINCT f.object_key) AS n FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_job') d ON d.job_key = f.object_key WHERE f.object_type = 'JOB' AND d.job_key IS NULL
  UNION ALL SELECT 'PIPELINE', count(DISTINCT f.object_key) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_pipeline') d ON d.pipeline_key = f.object_key WHERE f.object_type = 'PIPELINE' AND d.pipeline_key IS NULL
  UNION ALL SELECT 'WAREHOUSE', count(DISTINCT f.object_key) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_warehouse') d ON d.warehouse_key = f.object_key WHERE f.object_type = 'WAREHOUSE' AND d.warehouse_key IS NULL
  UNION ALL SELECT 'CLUSTER', count(DISTINCT f.object_key) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_cluster') d ON d.cluster_key = f.object_key WHERE f.object_type = 'CLUSTER' AND d.cluster_key IS NULL
  UNION ALL SELECT 'NOTEBOOK', count(DISTINCT f.object_key) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_notebook') d ON d.notebook_key = f.object_key WHERE f.object_type = 'NOTEBOOK' AND d.notebook_key IS NULL
  UNION ALL SELECT 'ENDPOINT', count(DISTINCT f.object_key) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_endpoint') d ON d.endpoint_key = f.object_key WHERE f.object_type = 'ENDPOINT' AND d.endpoint_key IS NULL
  UNION ALL SELECT 'APP', count(DISTINCT f.object_key) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_app') d ON d.app_key = f.object_key WHERE f.object_type = 'APP' AND d.app_key IS NULL
  UNION ALL SELECT 'WORKSPACE', count(DISTINCT f.workspace_id) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_workspace') d ON d.workspace_key = f.workspace_id WHERE d.workspace_key IS NULL
  UNION ALL SELECT 'IDENTITY', count(DISTINCT f.run_as) FROM f LEFT JOIN IDENTIFIER(:catalog || '.' || :schema || '.dim_identity') d ON d.identity_key = f.run_as WHERE f.run_as IS NOT NULL AND d.identity_key IS NULL
),
checks AS (
  SELECT concat('unique_key:', t) AS check_name, CASE WHEN n = k THEN 'PASS' ELSE 'FAIL' END AS status, concat(n, ' rows, ', k, ' distinct keys') AS details FROM dims
  UNION ALL
  SELECT 'fact_grain_unique', CASE WHEN n = k THEN 'PASS' ELSE 'FAIL' END, concat(n, ' rows, ', k, ' distinct grains')
  FROM (SELECT count(*) AS n, count(DISTINCT concat_ws('|', usage_date, workspace_id, billing_origin_product, sku_name, usage_unit, compute_type, object_type, coalesce(object_key, ''), coalesce(run_as, ''), coalesce(genie_surface, ''), coalesce(genie_channel, ''))) AS k FROM f)
  UNION ALL
  SELECT 'reconcile_total_to_the_cent', CASE WHEN fact_cost = direct_cost THEN 'PASS' ELSE 'FAIL' END, concat('fact ', fact_cost, ' direct ', direct_cost) FROM recon_total
  UNION ALL
  SELECT 'reconcile_dbus_parity', CASE WHEN abs(fact_dbus - direct_dbus) < 0.000001 THEN 'PASS' ELSE 'FAIL' END, concat('fact ', fact_dbus, ' usage ', direct_dbus) FROM recon_total
  UNION ALL
  SELECT 'reconcile_by_product', CASE WHEN count_if(coalesce(fact_cost, 0) <> coalesce(direct_cost, 0)) = 0 THEN 'PASS' ELSE 'FAIL' END,
         concat(count(*), ' products, ', count_if(coalesce(fact_cost, 0) <> coalesce(direct_cost, 0)), ' differ') FROM recon_product
  UNION ALL
  SELECT 'unpriced_rows', 'INFO', concat(coalesce(sum(unpriced_rows), 0), ' usage rows without a list price (Genie free usage excluded by design)') FROM f
  UNION ALL
  SELECT 'job_names_by_source', 'INFO', concat_ws(', ', collect_list(concat(name_source, ': ', n)))
  FROM (SELECT name_source, count(*) AS n FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_job') GROUP BY name_source)
  UNION ALL
  SELECT 'jobs_with_id_only_name', 'INFO', concat(count(*), ' jobs have no name in the jobs table or in usage, so the id is shown')
  FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_job') WHERE name_source = 'id'
  UNION ALL
  SELECT 'job_runs_reconcile_spend_to_the_cent', CASE WHEN coalesce(jr_cost, 0) = coalesce(f_cost, 0) THEN 'PASS' ELSE 'FAIL' END, concat('job runs ', jr_cost, ' fact_spend_daily JOB ', f_cost) FROM jr_recon
  UNION ALL
  SELECT 'job_runs_reconcile_dbus_parity', CASE WHEN abs(coalesce(jr_dbus, 0) - coalesce(f_dbus, 0)) < 0.000001 THEN 'PASS' ELSE 'FAIL' END, concat('job runs ', jr_dbus, ' fact_spend_daily JOB ', f_dbus) FROM jr_recon
  UNION ALL
  SELECT 'job_runs_grain_unique', CASE WHEN n = k THEN 'PASS' ELSE 'FAIL' END, concat(n, ' rows, ', k, ' distinct grains')
  FROM (SELECT count(*) AS n, count(DISTINCT concat_ws('|', usage_date, workspace_id, job_key, coalesce(run_id, ''), coalesce(sku_name, ''), compute_type, run_started)) AS k FROM jr)
  UNION ALL
  SELECT 'job_runs_one_start_row_per_run', CASE WHEN n = k THEN 'PASS' ELSE 'FAIL' END, concat(n, ' run start rows, ', k, ' distinct runs')
  FROM (SELECT count(*) AS n, count(DISTINCT concat_ws('|', workspace_id, run_id)) AS k FROM jr WHERE run_started = 1)
  UNION ALL
  SELECT 'job_runs_result_states', 'INFO', coalesce(concat_ws(', ', collect_list(concat(result_state, ': ', n))), 'no runs')
  FROM (SELECT result_state, sum(run_started) AS n FROM jr WHERE run_started = 1 GROUP BY result_state)
  UNION ALL
  SELECT 'job_runs_repaired', 'INFO', concat(coalesce(sum(CASE WHEN run_started = 1 AND is_repaired THEN 1 ELSE 0 END), 0), ' runs have more than one row with a result_state (treated as repaired)') FROM jr
  UNION ALL
  SELECT 'job_runs_spend_not_in_timeline', 'INFO', concat(count(DISTINCT concat_ws('|', workspace_id, coalesce(run_id, ''))), ' runs (or usage without a run id) have spend but no row in job_run_timeline') FROM jr WHERE NOT in_timeline
  UNION ALL
  SELECT 'tag_untagged_reconcile_to_the_cent', CASE WHEN coalesce(a, 0) = coalesce(b, 0) THEN 'PASS' ELSE 'FAIL' END, concat('tag fact ', a, ' direct ', b)
  FROM (SELECT (SELECT round(sum(list_cost_usd), 2) FROM ft WHERE tag_key = '(untagged)') AS a, (SELECT round(sum(cost), 2) FROM direct WHERE tags IS NULL OR size(tags) = 0) AS b)
  UNION ALL
  SELECT 'tag_tagged_reconcile_to_the_cent', CASE WHEN coalesce(a, 0) = coalesce(b, 0) THEN 'PASS' ELSE 'FAIL' END, concat('tag fact ', a, ' direct (cost times tag count) ', b)
  FROM (SELECT (SELECT round(sum(list_cost_usd), 2) FROM ft WHERE tag_key <> '(untagged)') AS a, (SELECT round(sum(cost * size(tags)), 2) FROM direct WHERE size(tags) > 0) AS b)
  UNION ALL
  SELECT concat('orphans:', object_type), CASE WHEN n = 0 THEN 'PASS' ELSE 'INFO' END, concat(n, ' keys without a dimension row, names fall back to the id') FROM orphans
)
SELECT current_timestamp(), :mode, check_name, status, details FROM checks;
