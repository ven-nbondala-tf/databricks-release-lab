-- Spend by product over the last 30 days, at list price (not an invoice).
SELECT u.billing_origin_product,
       ROUND(SUM(u.usage_quantity), 2) AS dbus,
       ROUND(SUM(u.usage_quantity * p.pricing.default), 2) AS list_price_usd
FROM system.billing.usage u
JOIN system.billing.list_prices p
  ON u.sku_name = p.sku_name
 AND u.usage_unit = p.usage_unit
 AND u.usage_start_time >= p.price_start_time
 AND (p.price_end_time IS NULL OR u.usage_start_time < p.price_end_time)
WHERE u.usage_date >= date_sub(current_date(), 30)
GROUP BY u.billing_origin_product
ORDER BY list_price_usd DESC
LIMIT 10;
