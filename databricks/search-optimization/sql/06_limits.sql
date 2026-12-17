-- Step 6: the limits, each with the error it returns. Run on small scratch tables.
-- Scratch table: CREATE TABLE <catalog>.<schema>.scratch_<suffix> CLUSTER BY (event_time)
--   TBLPROPERTIES (delta.enableRowTracking = true) AS SELECT current_timestamp() AS event_time, id, 'INFO' AS level,
--   uuid() AS request_id, concat('connection timeout after 30s on host ', id) AS message, CAST(id AS INT) AS n FROM range(1000);

-- Unsupported column type (INT, TIMESTAMP)
ALTER TABLE <catalog>.<schema>.scratch_<suffix> ALTER COLUMN n ENABLE SEARCH OPTIMIZATION SUBSTRING;

-- Row filter after search optimization is on
ALTER TABLE <catalog>.<schema>.scratch_<suffix> ALTER COLUMN message ENABLE SEARCH OPTIMIZATION SUBSTRING;
CREATE OR REPLACE FUNCTION <catalog>.<schema>.rf_<suffix>(lvl STRING) RETURN lvl <> 'SECRET';
ALTER TABLE <catalog>.<schema>.scratch_<suffix> SET ROW FILTER <catalog>.<schema>.rf_<suffix> ON (level);

-- Search optimization after a row filter (on a second scratch table that already has the filter)
ALTER TABLE <catalog>.<schema>.scratch2_<suffix> ALTER COLUMN message ENABLE SEARCH OPTIMIZATION SUBSTRING;

-- Rename an optimized column (column mapping enabled on the table)
ALTER TABLE <catalog>.<schema>.scratch3_<suffix> RENAME COLUMN message TO msg;
-- Disable first, rename, enable on the new name
ALTER TABLE <catalog>.<schema>.scratch3_<suffix> ALTER COLUMN message DISABLE SEARCH OPTIMIZATION SUBSTRING;
ALTER TABLE <catalog>.<schema>.scratch3_<suffix> RENAME COLUMN message TO msg;
ALTER TABLE <catalog>.<schema>.scratch3_<suffix> ALTER COLUMN msg ENABLE SEARCH OPTIMIZATION SUBSTRING;

-- Patterns with two literal parts, and a short word
SELECT count(*) FROM <catalog>.<schema>.logs_<suffix> WHERE message LIKE '%conn%timeout%';
SELECT count(*) FROM <catalog>.<schema>.logs_<suffix> WHERE message LIKE '%conn%';
SELECT count(*) FROM <catalog>.<schema>.logs_<suffix> WHERE search_word(message, 'err');
