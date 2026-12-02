-- Clean-up candidates: large tables that no lineage record shows as a source in the last 90 days.
-- System tables have no "last accessed" column, so this uses table lineage as a stand-in.
-- Lineage covers reads from Databricks compute only, so check an owner before you drop anything.
WITH latest AS (
  SELECT catalog_name, schema_name, table_name, table_owner, active_bytes
  FROM system.storage.table_metrics_history
  WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
    AND table_dropped_time IS NULL
),
reads AS (
  SELECT source_table_catalog AS catalog_name, source_table_schema AS schema_name, source_table_name AS table_name,
         MAX(event_time) AS last_read
  FROM system.access.table_lineage
  WHERE source_table_full_name IS NOT NULL AND event_time >= date_sub(current_date(), 90)
  GROUP BY 1, 2, 3
)
SELECT CONCAT_WS('.', l.catalog_name, l.schema_name, l.table_name) AS table, l.table_owner,
       ROUND(l.active_bytes / 1e6, 2) AS active_mb, r.last_read
FROM latest l LEFT JOIN reads r USING (catalog_name, schema_name, table_name)
WHERE r.last_read IS NULL
ORDER BY l.active_bytes DESC
LIMIT 10;
