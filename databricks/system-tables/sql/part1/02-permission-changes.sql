-- Who changed permissions in the last 30 days.
SELECT event_time, user_identity.email AS changed_by, action_name,
       request_params['securable_type'] AS securable_type,
       request_params['securable_full_name'] AS securable
FROM system.access.audit
WHERE event_date >= date_sub(current_date(), 30)
  AND service_name = 'unityCatalog'
  AND action_name = 'updatePermissions'
ORDER BY event_time DESC
LIMIT 10;
