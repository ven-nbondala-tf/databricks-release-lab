-- Warehouse start and stop events in the last 30 days.
SELECT warehouse_id, event_type, COUNT(*) AS events, MAX(event_time) AS latest
FROM system.compute.warehouse_events
WHERE event_time >= date_sub(current_date(), 30)
GROUP BY warehouse_id, event_type
ORDER BY warehouse_id, events DESC;
