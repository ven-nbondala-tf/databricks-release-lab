-- Storage by catalog and schema in the latest snapshot.
SELECT catalog_name, schema_name, COUNT(*) AS tables, ROUND(SUM(active_bytes) / 1e6, 2) AS active_mb
FROM system.storage.table_metrics_history
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND table_dropped_time IS NULL
GROUP BY catalog_name, schema_name
ORDER BY SUM(active_bytes) DESC
LIMIT 10;
