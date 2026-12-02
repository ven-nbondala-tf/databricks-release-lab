-- Bytes VACUUM could free and bytes kept for time travel, from the latest snapshot.
-- These columns are NULL unless the account has the total storage metrics feature.
SELECT CONCAT_WS('.', catalog_name, schema_name, table_name) AS table,
       ROUND(active_bytes / 1e6, 2) AS active_mb, ROUND(vacuumable_bytes / 1e6, 2) AS vacuumable_mb,
       ROUND(time_travel_bytes / 1e6, 2) AS time_travel_mb, ROUND(total_bytes / 1e6, 2) AS total_mb
FROM system.storage.table_metrics_history
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND table_dropped_time IS NULL
ORDER BY active_bytes DESC
LIMIT 5;
