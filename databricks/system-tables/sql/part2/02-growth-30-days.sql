-- Growth over the last 30 days: latest snapshot against the oldest snapshot in the window.
WITH snap AS (
  SELECT table_id, CONCAT_WS('.', catalog_name, schema_name, table_name) AS table, snapshot_date, active_bytes
  FROM system.storage.table_metrics_history
  WHERE snapshot_date >= date_sub(current_date(), 30) AND table_dropped_time IS NULL
),
ends AS (
  SELECT table_id, table,
         MAX_BY(active_bytes, snapshot_date) AS now_bytes,
         MIN_BY(active_bytes, snapshot_date) AS then_bytes,
         MIN(snapshot_date) AS first_seen
  FROM snap GROUP BY table_id, table
  HAVING MAX(snapshot_date) = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
)
SELECT table, first_seen, ROUND(then_bytes / 1e6, 2) AS then_mb, ROUND(now_bytes / 1e6, 2) AS now_mb,
       ROUND((now_bytes - then_bytes) / 1e6, 2) AS growth_mb
FROM ends
ORDER BY now_bytes - then_bytes DESC
LIMIT 10;
