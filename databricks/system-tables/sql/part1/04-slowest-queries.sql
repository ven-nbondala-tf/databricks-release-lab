-- The slowest finished queries this week.
SELECT start_time, executed_by, ROUND(total_duration_ms / 1000, 1) AS seconds,
       ROUND(read_bytes / 1e6, 1) AS read_mb, LEFT(REGEXP_REPLACE(statement_text, '\\s+', ' '), 60) AS statement
FROM system.query.history
WHERE start_time >= date_sub(current_date(), 7)
  AND execution_status = 'FINISHED'
ORDER BY total_duration_ms DESC
LIMIT 10;
