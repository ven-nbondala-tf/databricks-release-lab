-- Step 3: the eight test queries. Run each as count(*) and as SELECT * ... LIMIT 100.
-- Each API call is its own session, so a plain SET use_cached_result = false does not carry over.
-- Put a unique literal (<run-tag>) in the select list of every run so the result cache is never used.
-- Check the flag afterwards: from_result_cache must be false.

-- Q1
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE request_id = '<needle-uuid>';
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE request_id = '<needle-uuid>' LIMIT 100;

-- Q2
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE request_id LIKE '%<last 12 characters of the needle>%';
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE request_id LIKE '%<last 12 characters of the needle>%' LIMIT 100;

-- Q3
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE message LIKE '%timeout%';
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE message LIKE '%timeout%' LIMIT 100;

-- Q4
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE message ILIKE '%TIMEOUT%';
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE message ILIKE '%TIMEOUT%' LIMIT 100;

-- Q5
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE contains(message, 'timeout');
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE contains(message, 'timeout') LIMIT 100;

-- Q6
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE message LIKE '%err%';
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE message LIKE '%err%' LIMIT 100;

-- Q7
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE search_substring(message, 'timeout');
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE search_substring(message, 'timeout') LIMIT 100;

-- Q8
SELECT count(*) AS n, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE search_word(message, 'timeout');
SELECT *, '<run-tag>' AS run_tag FROM <catalog>.<schema>.logs_<suffix> WHERE search_word(message, 'timeout') LIMIT 100;

-- Read the numbers for each statement (rows can take a few minutes to appear):
SELECT statement_id, total_duration_ms, read_files, pruned_files, read_bytes, read_files_bytes, from_result_cache
FROM system.query.history
WHERE statement_id IN ('<statement-id>');
