-- Step 7: the deprecated syntax and functions, and the migration check.
CREATE SEARCH INDEX idx_<suffix> ON <catalog>.<schema>.logs_<suffix> (message);
SELECT count(*) FROM <catalog>.<schema>.logs_<suffix> WHERE isearch(message, 'timeout');
SELECT count(*) FROM <catalog>.<schema>.logs_<suffix> WHERE search(message, 'timeout');
-- Replacement:
SELECT count(*) FROM <catalog>.<schema>.logs_<suffix> WHERE search_substring(message, 'TIMEOUT', case => 'insensitive');

-- Migration check from the documentation: list the indexes, then describe each one.
-- A full-text search index has a Tokenizer property; other index kinds do not.
DESCRIBE TABLE EXTENDED <catalog>.<schema>.logs_<suffix>;
DESCRIBE INDEX <catalog>.<schema>.`<index-name>`;
-- Per the documentation, drop a full-text search index with DROP INDEX IF EXISTS <index-name>,
-- then enable search optimization on the columns it covered: SUBSTRING for ngram, WORD for split.
