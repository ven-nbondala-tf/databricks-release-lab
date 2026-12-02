-- What predictive optimization did in the last 30 days.
SELECT operation_type, operation_status, COUNT(*) AS operations, ROUND(SUM(usage_quantity), 4) AS dbus
FROM system.storage.predictive_optimization_operations_history
WHERE start_time >= date_sub(current_date(), 30)
GROUP BY operation_type, operation_status
ORDER BY operations DESC;
