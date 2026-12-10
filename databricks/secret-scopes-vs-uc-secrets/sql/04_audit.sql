-- Unity Catalog secret events, including denied calls (status 403).
SELECT event_time, service_name, action_name,
       response.status_code AS status,
       response.error_message AS error
FROM system.access.audit
WHERE event_date >= current_date() - 1
  AND service_name = 'unityCatalog'
  AND action_name IN ('getSecret', 'createSecret', 'updateSecret', 'listSecrets')
ORDER BY event_time DESC
LIMIT 20;

-- Secret scope events.
SELECT event_time, action_name,
       request_params['scope'] AS scope,
       request_params['key'] AS secret_key
FROM system.access.audit
WHERE event_date >= current_date() - 1
  AND service_name = 'secrets'
ORDER BY event_time DESC
LIMIT 20;
