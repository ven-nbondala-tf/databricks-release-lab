-- Rebuilds the refresh window of fact_spend_tag with REPLACE WHERE on usage_date.
-- One row per day, workspace, product, tag key and tag value. Usage with several tags is counted once per tag,
-- so the rows must be added up one tag key at a time. Usage with no tags is written with tag_key '(untagged)'.
-- Tag keys and values are kept exactly as stored. Price rules are the same as in fact_spend_daily.
-- Parameters: :catalog, :schema, :mode ('backfill' or 'incremental')
INSERT INTO IDENTIFIER(:catalog || '.' || :schema || '.fact_spend_tag')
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
tagged AS (
  SELECT usage_date, coalesce(workspace_id, '(account)') AS workspace_id, billing_origin_product, sku_name, t.tag_key, t.tag_value, usage_quantity, unit_price
  FROM priced LATERAL VIEW explode(custom_tags) t AS tag_key, tag_value
  UNION ALL
  SELECT usage_date, coalesce(workspace_id, '(account)'), billing_origin_product, sku_name, '(untagged)', '', usage_quantity, unit_price
  FROM priced WHERE custom_tags IS NULL OR size(custom_tags) = 0
)
SELECT
  usage_date, workspace_id, billing_origin_product, tag_key, tag_value,
  sum(usage_quantity) AS dbus,
  sum(CASE WHEN sku_name = 'GENIE_FREE_USAGE' THEN NULL ELSE usage_quantity * unit_price END) AS list_cost_usd,
  count(*) AS usage_rows
FROM tagged
GROUP BY usage_date, workspace_id, billing_origin_product, tag_key, tag_value;
