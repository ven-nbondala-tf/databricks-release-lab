-- Records what this run wrote. Parameters: :catalog, :schema, :mode
INSERT INTO IDENTIFIER(:catalog || '.' || :schema || '.meta_refresh')
WITH win AS (
  SELECT CASE WHEN :mode = 'backfill' THEN add_months(trunc(current_date(), 'MM'), -12) ELSE date_sub(current_date(), 7) END AS start_date
),
fact AS (SELECT count(*) AS n, max(usage_date) AS latest FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_daily') WHERE usage_date >= (SELECT start_date FROM win)),
latest AS (SELECT max(usage_date) AS d FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_daily'))
SELECT current_timestamp(), :mode, (SELECT start_date FROM win), 'fact_spend_daily', (SELECT n FROM fact), (SELECT d FROM latest)
UNION ALL SELECT current_timestamp(), :mode, (SELECT start_date FROM win), 'fact_spend_tag', (SELECT count(*) FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_tag') WHERE usage_date >= (SELECT start_date FROM win)), (SELECT d FROM latest)
UNION ALL SELECT current_timestamp(), :mode, (SELECT start_date FROM win), 'fact_job_runs_daily', (SELECT count(*) FROM IDENTIFIER(:catalog || '.' || :schema || '.fact_job_runs_daily') WHERE usage_date >= (SELECT start_date FROM win)), (SELECT d FROM latest)
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_workspace', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_workspace')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_job', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_job')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_pipeline', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_pipeline')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_cluster', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_cluster')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_warehouse', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_warehouse')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_notebook', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_notebook')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_endpoint', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_endpoint')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_app', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_app')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_identity', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_identity')
UNION ALL SELECT current_timestamp(), :mode, NULL, 'dim_date', count(*), (SELECT d FROM latest) FROM IDENTIFIER(:catalog || '.' || :schema || '.dim_date');
