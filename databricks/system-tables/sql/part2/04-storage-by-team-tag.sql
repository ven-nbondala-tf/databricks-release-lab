-- Storage by the team tag on each table (tables without the tag are grouped as untagged).
SELECT COALESCE(t.tag_value, 'untagged') AS team, COUNT(*) AS tables, ROUND(SUM(m.active_bytes) / 1e6, 2) AS active_mb
FROM system.storage.table_metrics_history m
LEFT JOIN system.information_schema.table_tags t
  ON t.catalog_name = m.catalog_name AND t.schema_name = m.schema_name AND t.table_name = m.table_name
 AND t.tag_name = 'team'
WHERE m.snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND m.table_dropped_time IS NULL
GROUP BY COALESCE(t.tag_value, 'untagged')
ORDER BY SUM(m.active_bytes) DESC;
