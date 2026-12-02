-- The 10 largest tables in the latest daily snapshot (active bytes: the data a query reads today).
SELECT CONCAT_WS('.', catalog_name, schema_name, table_name) AS table, table_type,
       ROUND(active_bytes / 1e6, 2) AS active_mb, active_files
FROM system.storage.table_metrics_history
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND table_dropped_time IS NULL
ORDER BY active_bytes DESC
LIMIT 10;
