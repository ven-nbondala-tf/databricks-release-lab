-- How much Zerobus Ingest committed per table in the last 30 days.
SELECT table_name AS table, COUNT(*) AS commits,
       SUM(committed_records) AS records, ROUND(SUM(committed_bytes) / 1e6, 2) AS mb
FROM system.lakeflow.zerobus_ingest
WHERE commit_time >= date_sub(current_date(), 30)
GROUP BY table_name
ORDER BY records DESC
LIMIT 10;
