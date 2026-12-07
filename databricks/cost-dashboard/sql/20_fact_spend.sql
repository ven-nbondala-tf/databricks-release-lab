-- Rebuilds the refresh window of fact_spend_daily with REPLACE WHERE on usage_date.
-- backfill: from the first day of the month 12 months ago (13 months). incremental: the last 7 days.
-- All-purpose usage is always keyed to its cluster, even when a job or notebook ran on it.
-- Usage rows are never deduplicated: RETRACTION and RESTATEMENT rows are summed as they are.
-- Price: list price in USD for the same sku_name, cloud and usage_unit, valid at usage_end_time.
-- Parameters: :catalog, :schema, :mode ('backfill' or 'incremental')
INSERT INTO IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_daily')
REPLACE WHERE usage_date >= (CASE WHEN :mode = 'backfill' THEN add_months(trunc(current_date(), 'MM'), -12) ELSE date_sub(current_date(), 7) END)
WITH priced AS (
  SELECT
    u.*,
    p.pricing.effective_list.default AS unit_price
  FROM system.billing.usage u
  LEFT JOIN system.billing.list_prices p
    ON  p.sku_name = u.sku_name
    AND p.cloud = u.cloud
    AND p.usage_unit = u.usage_unit
    AND p.currency_code = 'USD'
    AND u.usage_end_time >= p.price_start_time
    AND (p.price_end_time IS NULL OR u.usage_end_time < p.price_end_time)
  WHERE u.usage_date >= (CASE WHEN :mode = 'backfill' THEN add_months(trunc(current_date(), 'MM'), -12) ELSE date_sub(current_date(), 7) END)
),
keyed AS (
  SELECT
    usage_date,
    coalesce(workspace_id, '(account)') AS workspace_id,
    billing_origin_product, sku_name, usage_unit,
    CASE
      WHEN product_features.is_serverless = true THEN 'Serverless'
      WHEN product_features.is_serverless = false THEN 'Classic'
      WHEN sku_name LIKE '%SERVERLESS%' THEN 'Serverless'
      ELSE 'Not applicable'
    END AS compute_type,
    CASE
      WHEN billing_origin_product = 'ALL_PURPOSE' AND usage_metadata.cluster_id IS NOT NULL THEN 'CLUSTER'
      WHEN usage_metadata.job_id IS NOT NULL THEN 'JOB'
      WHEN usage_metadata.dlt_pipeline_id IS NOT NULL THEN 'PIPELINE'
      WHEN usage_metadata.warehouse_id IS NOT NULL THEN 'WAREHOUSE'
      WHEN usage_metadata.endpoint_id IS NOT NULL THEN 'ENDPOINT'
      WHEN usage_metadata.app_id IS NOT NULL THEN 'APP'
      WHEN usage_metadata.notebook_id IS NOT NULL THEN 'NOTEBOOK'
      WHEN usage_metadata.cluster_id IS NOT NULL THEN 'CLUSTER'
      ELSE 'OTHER'
    END AS object_type,
    CASE WHEN billing_origin_product = 'ALL_PURPOSE' AND usage_metadata.cluster_id IS NOT NULL THEN usage_metadata.cluster_id
         ELSE coalesce(usage_metadata.job_id, usage_metadata.dlt_pipeline_id, usage_metadata.warehouse_id, usage_metadata.endpoint_id,
                       usage_metadata.app_id, usage_metadata.notebook_id, usage_metadata.cluster_id) END AS object_id,
    identity_metadata.run_as AS run_as,
    usage_metadata.genie.surface AS genie_surface,
    usage_metadata.genie.channel AS genie_channel,
    usage_quantity,
    unit_price
  FROM priced
)
SELECT
  usage_date, workspace_id, billing_origin_product, sku_name, usage_unit, compute_type, object_type,
  CASE WHEN object_id IS NULL THEN NULL ELSE concat(workspace_id, ':', object_id) END AS object_key,
  run_as, genie_surface, genie_channel,
  sum(usage_quantity) AS dbus,
  sum(CASE WHEN sku_name = 'GENIE_FREE_USAGE' THEN usage_quantity ELSE 0 END) AS free_dbus,
  CASE WHEN sku_name = 'GENIE_FREE_USAGE' OR count_if(unit_price IS NOT NULL) = 0 THEN NULL
       ELSE sum(usage_quantity * unit_price) END AS list_cost_usd,
  count(*) AS usage_rows,
  count_if(unit_price IS NULL AND sku_name <> 'GENIE_FREE_USAGE') AS unpriced_rows
FROM keyed
GROUP BY usage_date, workspace_id, billing_origin_product, sku_name, usage_unit, compute_type, object_type,
         CASE WHEN object_id IS NULL THEN NULL ELSE concat(workspace_id, ':', object_id) END,
         run_as, genie_surface, genie_channel;
