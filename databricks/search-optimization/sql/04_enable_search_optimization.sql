-- Step 4: enable search optimization. Each statement returns in a few seconds; the index is built in the background.
ALTER TABLE <catalog>.<schema>.logs_<suffix> ALTER COLUMN message ENABLE SEARCH OPTIMIZATION SUBSTRING;
ALTER TABLE <catalog>.<schema>.logs_<suffix> ALTER COLUMN request_id ENABLE SEARCH OPTIMIZATION SUBSTRING;
ALTER TABLE <catalog>.<schema>.logs_<suffix> ALTER COLUMN message ENABLE SEARCH OPTIMIZATION WORD;
