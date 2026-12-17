-- Step 2: load the table in batches of 5,000,000 rows. Change the two range() bounds for each batch.
-- Ranges used: 0-5000000, 5000000-10000000, ... up to 200000000 (40 batches).
-- Planted rows, by construction:
--   needle:   id = 12345678 gets the fixed request_id <needle-uuid> (choose your own UUID).
--   incident: id % 4000 = 17 gets a time inside 2026-11-18 14:00 to 14:30 and the phrase
--             "connection timeout after 30s" (rows loaded / 4000: 5,000 at 20M rows, 50,000 at 200M rows).
--   "timeout" appears in no other message. The word list contains "error", "stderr" and "interrupt", so "err" is common.
INSERT INTO <catalog>.<schema>.logs_<suffix>
WITH base AS (
  SELECT id,
    array('request', 'handler', 'gateway', 'service', 'upload', 'download', 'session', 'payload', 'cache', 'worker', 'queue', 'token', 'status', 'update', 'create', 'delete', 'refresh', 'response', 'backend', 'client', 'device', 'record', 'stream', 'thread', 'metric', 'health', 'config', 'deploy', 'retry', 'commit', 'flush', 'batch', 'index', 'schema', 'table', 'volume', 'cluster', 'region', 'socket', 'proxy', 'filter', 'buffer', 'parser', 'writer', 'reader', 'error', 'stderr', 'interrupt') AS w,
    array('auth','billing','catalog','checkout','gateway','ingest','inventory','notify','orders','payments',
          'profile','reports','scheduler','search','shipping','storage','streaming','tracking','users','warehouse') AS svc,
    (id % 4000 = 17) AS is_incident
  FROM range(<start>, <end>)
), msg AS (
  SELECT *,
    array_join(transform(sequence(1, CASE WHEN is_incident THEN 10 + pmod(hash(id, 'n'), 3) ELSE 14 + pmod(hash(id, 'n'), 4) END),
                         i -> element_at(w, 1 + pmod(hash(id, i), size(w)))), ' ') AS words
  FROM base
)
SELECT
  CASE WHEN is_incident THEN timestamp_seconds(unix_timestamp(TIMESTAMP '2026-11-18 14:00:00') + pmod(hash(id, 't'), 1800))
       ELSE timestamp_seconds(unix_timestamp(TIMESTAMP '2026-11-01 00:00:00') + pmod(hash(id, 't'), 2592000)) END AS event_time,
  CASE WHEN id = 12345678 THEN '<needle-uuid>' ELSE uuid() END AS request_id,
  element_at(svc, 1 + pmod(hash(id, 's'), 20)) AS service,
  CASE WHEN pmod(hash(id, 'l'), 100) < 85 THEN 'INFO' WHEN pmod(hash(id, 'l'), 100) < 95 THEN 'WARN' ELSE 'ERROR' END AS level,
  CASE WHEN is_incident THEN concat(words, ' connection timeout after 30s') ELSE words END AS message
FROM msg;

-- After the last batch:
OPTIMIZE <catalog>.<schema>.logs_<suffix>;
DESCRIBE DETAIL <catalog>.<schema>.logs_<suffix>;
