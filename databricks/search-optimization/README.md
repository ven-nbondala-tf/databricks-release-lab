# Search optimization in Databricks: tested on 200 million rows

Medium article: https://medium.com/@nagarajubru/search-optimization-in-databricks-tested-on-200m-rows-3bcee2de5aea

Companion code for the guide on search optimization in Databricks. It builds a 200-million-row log table, times eight text filters before and after enabling search optimization, and records the limits and exact errors.

Tested on a serverless SQL warehouse, Databricks SQL 2026.48. Facts marked "(tested)" come from these runs. Every other fact comes from the documentation and carries a link.

## What it does
Search optimization builds an index on a column and keeps it up to date. Queries that filter on text can then skip files that cannot contain a match. It supports `search_substring`, `contains`, `startswith`, `endswith`, `LIKE` and `ILIKE` through the SUBSTRING mode, and whole-word matching with `search_word` through the WORD mode ([docs](https://docs.databricks.com/optimizations/search-optimization)).

## Prerequisites
From the [documentation](https://docs.databricks.com/optimizations/search-optimization):
- Databricks Runtime 19 or above.
- A Unity Catalog managed Delta Lake or Iceberg table, not a streaming table, materialized view or shallow clone, with row tracking (`delta.enableRowTracking = true`).
- Predictive optimization enabled for the table.
- A table that is partitioned, uses liquid clustering with clustering columns, or uses `CLUSTER BY AUTO`. Unless it is partitioned or clustered by a `DATE`, `TIMESTAMP` or `TIMESTAMP_NTZ` column, the table must hold 1 TB of data or less.
- Fewer than 10 indexes on the table. Each column and search mode counts as one index.
- No row filters or column masks on the table, including ones that ABAC policies apply.
- `SELECT` and `MODIFY` on the table, and `USE SCHEMA` and `USE CATALOG` on its parents.
- A column of type `STRING` (UTF8_BINARY collation), `VARIANT`, `STRUCT`, `ARRAY` or `MAP`.

## Run order
| File | Step |
|---|---|
| `sql/01_create_table.sql` | Create the table |
| `sql/02_load_batch.sql` | Load 5,000,000 rows per batch, then `OPTIMIZE` |
| `sql/03_queries.sql` | Eight queries, each as `count(*)` and as `LIMIT 100`, run three times |
| `sql/04_enable_search_optimization.sql` | Enable SUBSTRING and WORD |
| `sql/05_monitor_index.sql` | `DESCRIBE TABLE EXTENDED` and `DESCRIBE INDEX` |
| `sql/06_limits.sql` | Limits and the errors they return |
| `sql/07_deprecated_and_migration.sql` | Deprecated syntax and the migration check |
| `sql/08_cleanup.sql` | Cleanup |

Replace `<catalog>`, `<schema>` and `<suffix>` with your own values. Use a random suffix so nothing collides.

## Test table
`logs_<suffix>`: managed Delta, `CLUSTER BY (event_time)`, row tracking on. Columns: `event_time` (30 days), `request_id` (a UUID per row), `service` (20 values), `level`, `message` (85 to 143 characters from a list of common words).

| Stage | Rows | Files | Size |
|---|---|---|---|
| Small | 20,000,000 | 17 | 989,606,755 bytes |
| Large | 200,000,000 | 176 | 9,575,551,404 bytes |

Planted rows (tested, counted with SQL after the load):

| What | 20M rows | 200M rows |
|---|---|---|
| Needle: one fixed `request_id` | 1 | 1 |
| Incident: "connection timeout after 30s" inside one 30-minute window, and the only rows containing "timeout" | 5,000 | 50,000 |
| Rows whose message contains `err` (from "error", "stderr", "interrupt") | 12,623,639 | 126,260,720 |

The result cache was bypassed on every run by adding a unique literal to the select list of each statement. `from_result_cache` was false for all 192 timed runs (tested).

## Results at 200 million rows
Count queries, three runs each. "Median" is the median of the three runs. "First run" is shown separately because the first run after enabling search optimization was slower for Q3. Numbers come from `system.query.history` (`total_duration_ms`, `read_files`, `read_bytes`). The `pruned_files` column is not used: for a 176-file table it reported 351 (tested), more than the table has.

| Query | Filter | Rows | Files read (before / after) | Data read (before / after) | Median (before / after) | Speedup | First run (before / after) |
|---|---|---|---|---|---|---|---|
| Q1 | `request_id = '<needle>'` | 1 | 176 / 176 | 3.74 GB / 3.74 GB | 1.22 s / 1.25 s | 1.0x | 1.27 s / 1.35 s |
| Q2 | `request_id LIKE '%<last 12 characters>%'` | 1 | 176 / 176 | 3.74 GB / 3.74 GB | 1.23 s / 1.35 s | 0.9x | 1.23 s / 1.42 s |
| Q3 | `message LIKE '%timeout%'` | 50,000 | 176 / 12 | 5.07 GB / 228 MB | 3.48 s / 733 ms | 4.7x | 3.48 s / 1.90 s |
| Q4 | `message ILIKE '%TIMEOUT%'` | 50,000 | 176 / 12 | 5.07 GB / 228 MB | 4.63 s / 747 ms | 6.2x | 4.59 s / 744 ms |
| Q5 | `contains(message, 'timeout')` | 50,000 | 176 / 12 | 5.07 GB / 228 MB | 3.54 s / 684 ms | 5.2x | 3.54 s / 703 ms |
| Q6 | `message LIKE '%err%'` | 126,260,720 | 176 / 176 | 5.07 GB / 5.07 GB | 3.62 s / 3.69 s | 1.0x | 3.63 s / 3.83 s |
| Q7 | `search_substring(message, 'timeout')` | 50,000 | 176 / 12 | 5.07 GB / 228 MB | 3.68 s / 696 ms | 5.3x | 3.75 s / 703 ms |
| Q8 | `search_word(message, 'timeout')` | 50,000 | 176 / 2 | 5.07 GB / 28 MB | 3.88 s / 698 ms | 5.6x | 3.90 s / 954 ms |

![Summary of a Q3 run before search optimization: 176 files read](images/Q3-before-summary.png)

*Q3 before: all 176 files are read.*

![Summary of a Q3 run after search optimization: 12 files read, 97 percent of files pruned](images/Q3-after-summary.png)

*Q3 after: 12 files are read and 97 percent of files are skipped.*

![Summary of a Q6 run after search optimization: 176 files read](images/Q6-after-summary.png)

*Q6 after: `LIKE '%err%'` still reads all 176 files.*

![Summary of a Q2 run after search optimization: 176 files read](images/Q2-after-summary.png)

*Q2 after: the `request_id` filter still reads all 176 files.*

The same queries with `LIMIT 100`:

| Query | Filter | Rows | Files read (before / after) | Data read (before / after) | Median (before / after) | Speedup | First run (before / after) |
|---|---|---|---|---|---|---|---|
| Q1 | `request_id = '<needle>'` | 1 | 176 / 176 | 3.94 GB / 4.02 GB | 1.24 s / 1.35 s | 0.9x | 1.28 s / 1.31 s |
| Q2 | `request_id LIKE '%<last 12 characters>%'` | 1 | 176 / 176 | 3.94 GB / 4.02 GB | 1.27 s / 1.41 s | 0.9x | 1.27 s / 1.45 s |
| Q3 | `message LIKE '%timeout%'` | 100 | 176 / 12 | 5.25 GB / 249 MB | 3.42 s / 548 ms | 6.2x | 3.40 s / 629 ms |
| Q4 | `message ILIKE '%TIMEOUT%'` | 100 | 176 / 12 | 5.25 GB / 249 MB | 4.48 s / 557 ms | 8.1x | 4.54 s / 557 ms |
| Q5 | `contains(message, 'timeout')` | 100 | 176 / 12 | 5.25 GB / 249 MB | 3.44 s / 557 ms | 6.2x | 3.44 s / 593 ms |
| Q6 | `message LIKE '%err%'` | 100 | 176 / 176 | 87 MB / 87 MB | 543 ms / 354 ms | 1.5x | 543 ms / 354 ms |
| Q7 | `search_substring(message, 'timeout')` | 100 | 176 / 12 | 5.29 GB / 249 MB | 3.64 s / 555 ms | 6.6x | 3.70 s / 619 ms |
| Q8 | `search_word(message, 'timeout')` | 100 | 176 / 2 | 5.29 GB / 49 MB | 3.81 s / 547 ms | 7.0x | 3.90 s / 559 ms |

At 20 million rows the same filters skip files too (17 files read down to 3), but each query already takes under a second, so the time barely changes (0.9x to 1.2x for the count queries).

| Query | Filter | Rows | Files read (before / after) | Data read (before / after) | Median (before / after) | Speedup | First run (before / after) |
|---|---|---|---|---|---|---|---|
| Q1 | `request_id = '<needle>'` | 1 | 17 / 17 | 374 MB / 374 MB | 544 ms / 472 ms | 1.2x | 686 ms / 624 ms |
| Q2 | `request_id LIKE '%<last 12 characters>%'` | 1 | 17 / 17 | 374 MB / 374 MB | 505 ms / 552 ms | 0.9x | 497 ms / 816 ms |
| Q3 | `message LIKE '%timeout%'` | 5,000 | 17 / 3 | 507 MB / 198 MB | 749 ms / 704 ms | 1.1x | 710 ms / 1.93 s |
| Q4 | `message ILIKE '%TIMEOUT%'` | 5,000 | 17 / 3 | 507 MB / 198 MB | 912 ms / 736 ms | 1.2x | 1.02 s / 770 ms |
| Q5 | `contains(message, 'timeout')` | 5,000 | 17 / 3 | 507 MB / 198 MB | 768 ms / 733 ms | 1.0x | 796 ms / 745 ms |
| Q6 | `message LIKE '%err%'` | 12,623,639 | 17 / 17 | 507 MB / 507 MB | 760 ms / 821 ms | 0.9x | 799 ms / 787 ms |
| Q7 | `search_substring(message, 'timeout')` | 5,000 | 17 / 3 | 507 MB / 198 MB | 811 ms / 715 ms | 1.1x | 811 ms / 715 ms |
| Q8 | `search_word(message, 'timeout')` | 5,000 | 17 / 3 | 507 MB / 59 MB | 819 ms / 730 ms | 1.1x | 831 ms / 932 ms |

What this shows (tested):
- Q3, Q4, Q5, Q7 and Q8 are accelerated. `ILIKE` and `contains` behave like `LIKE`.
- Q6 is not accelerated. `%err%` has three-characters and the SUBSTRING mode needs five ([docs](https://docs.databricks.com/optimizations/search-optimization)).
- Q8 reads 2 files, against 12 for the substring queries.
- Q1 (equality) and Q2 (`LIKE` on `request_id`) are not accelerated. See "The request_id index" below.
- `LIKE '%conn%timeout%'` is accelerated and reads the same 12 files as `%timeout%`. `LIKE '%conn%'` alone reads all 176 files. The rule in the [docs](https://docs.databricks.com/optimizations/search-optimization) is that at least one literal part must meet the minimum length.
- `search_word(message, 'err')` is accelerated with a three-character word. It reads 1 file and returns 0 rows, because `err` is never a whole word in this data.
- `search_word(message, 'error')` returns 55,650,522 rows and reads all 176 files. A filter that matches many files cannot skip them.

## The build
- Each `ALTER TABLE ... ENABLE SEARCH OPTIMIZATION` returns in 2 to 3 seconds at both sizes (tested). The index is built in the background by predictive optimization ([docs](https://docs.databricks.com/optimizations/search-optimization)).
- `DESCRIBE INDEX` shows Staleness Percentage 100 and size 0 right after the ALTER (tested). For 20M rows it showed 0 at the first check, 5.1 minutes later. For 200M rows it still showed 100 at 5.2 minutes and showed 0 at 10.3 minutes (tested). The checks were 5 minutes apart, so the 20M build took at most 5.1 minutes and the 200M build between 5.2 and 10.3 minutes.
- A Q3 run during the build returned the correct count (5,000 and 50,000 rows) and read every file (tested). Until the build finishes, queries return correct results without acceleration ([docs](https://docs.databricks.com/optimizations/full-text-search-indexes)).

| Index | Size at 20M rows | Size at 200M rows |
|---|---|---|
| SUBSTRING on `message` | 152.8 MiB | 1457.5 MiB |
| SUBSTRING on `request_id` | 1189.2 MiB | 11.6 GiB |
| WORD on `message` | 31.8 KiB | 212.2 KiB |

SUBSTRING and WORD can both be enabled on the same column (tested).

## The request_id index
Enabling SUBSTRING on `request_id` did not skip any file for any of seven filter shapes: equality, `LIKE '%...%'`, a prefix `LIKE`, `search_substring` with the last 12 characters and with the whole value, `contains` and `startswith` (tested: all seven at 20M rows, equality and `LIKE '%...%'` also at 200M rows). An 8 file table with 25,000 rows per file also skipped nothing (tested).

A check on the 200M table (tested): all 176 files contain all 8 of the five-character substrings of the needle's last 12 characters, and only 1 file contains the full 12 characters. Three sampled files each hold all 1,048,576 possible five-character hex substrings. With random UUIDs and files of 0.6 to 1.9 million rows, every file looks like a candidate. That fits the result, but it does not explain the 8 file table. The `request_id` index was 11.6 GiB, larger than the 8.9 GiB table, and it skipped nothing. Check files read for your own data before relying on the index for random identifiers.

## Limits and exact errors (tested)
Statements are in `sql/06_limits.sql` and `sql/07_deprecated_and_migration.sql`. Names in the messages are replaced with placeholders.

| Action | Result |
|---|---|
| `ENABLE SEARCH OPTIMIZATION` on an `INT` or `TIMESTAMP` column | `[SEARCH_REQUIRES_SEARCHABLE_COLUMNS.UNSUPPORTED_COLUMN_TYPE] ENABLE SEARCH OPTIMIZATION requires searchable columns: STRING with UTF8_BINARY collation, VARIANT, STRUCT (with searchable fields), or ARRAY of searchable types. Column `n` has type "INT", which is not searchable. Use a column with a searchable type. SQLSTATE: 42809` |
| `SET ROW FILTER` on a table that has search optimization | `[ErrorClass=INVALID_PARAMETER_VALUE.ROW_COLUMN_ACCESS_POLICIES_NOT_SUPPORTED_ON_INDEXED_TABLES] Cannot set row-level security, column masking, or ABAC policies on table <table> because it has one or more secondary indexes. Drop the secondary indexes before adding policies.` The ALTER fails. Queries on the table are unaffected. |
| `ENABLE SEARCH OPTIMIZATION` on a table that has a row filter | `[ROW_LEVEL_SECURITY_INDEX_CREATION_UNSUPPORTED] Cannot create index ON TABLE <table> because the table has a row level security policy defined. SQLSTATE: 0A000` |
| `RENAME COLUMN` on an optimized column, column mapping off | `[DELTA_UNSUPPORTED_RENAME_COLUMN.ENABLE_COLUMN_MAPPING] Column rename is not supported for your Delta table. Enable Column Mapping on your Delta table with mapping mode 'name' ...` |
| `RENAME COLUMN` on an optimized column, column mapping on | `[DELTA_UNSUPPORTED_CHANGE_ON_COLUMNS_WITH_INDEX] Cannot alter column(s) `message` because they are part of one or more indexes. Drop the index(es) first, then retry the operation.` |

The rename works after `DISABLE SEARCH OPTIMIZATION SUBSTRING` on the column. Enabling it again on the new name works (tested). The [docs](https://docs.databricks.com/optimizations/search-optimization) list further limits: no acceleration for time travel, change data feed reads, streaming reads, or tables shared through OpenSharing. A row filter, column mask or ABAC policy added after search optimization is on fails on the table itself. An ABAC policy created on the schema or catalog instead succeeds and the index stays, but queries are no longer accelerated and the index is no longer maintained, with no error.

## Deprecated syntax and migration
(tested) on the serverless SQL warehouse:

| Statement | Result |
|---|---|
| `CREATE SEARCH INDEX idx ON <table> (message)` | `[INVALID_STATEMENT_OR_CLAUSE] The statement or clause: CREATE SEARCH INDEX is not valid. SQLSTATE: 42601` |
| `isearch(message, 'timeout')` | `[SEARCH_LEGACY_FUNCTION_UNAVAILABLE] The function `isearch` is no longer available. Use search_substring(<column>, <needle>, case => 'insensitive') instead. SQLSTATE: 42883` |
| `search(message, 'timeout')` | `[SEARCH_LEGACY_FUNCTION_UNAVAILABLE] The function `search` is no longer available. Use search_substring(<column>, <needle>) instead. SQLSTATE: 42883` |
| `search_substring(message, 'TIMEOUT', case => 'insensitive')` | Runs and returns the matching rows |

To find out what a table has, the [documentation](https://docs.databricks.com/optimizations/full-text-search-indexes) says to run `DESCRIBE TABLE EXTENDED`, read the `# Indexes` section, and run `DESCRIBE INDEX` on each index. A full-text search index has a `Tokenizer` property, and other kinds of indexes do not. Search optimization indexes show the same properties. For the SUBSTRING mode the tokenizer is `{"techniques": "ngram", "parameter": "5"}` (tested). The documentation then says to drop old full-text search indexes with `DROP INDEX IF EXISTS` and enable search optimization on each column they covered: SUBSTRING for an ngram index and WORD for a split index.

## Expected result
Filters with a selective literal of five or more characters on an optimized `message` column read a small share of the files and run several times faster on the 200-million-row table. Short patterns and random identifiers read every file.

## Cleanup
Run `sql/08_cleanup.sql`. Dropping the table removes its search indexes (tested: the internal index tables were gone after the drop).

## References
- [Search optimization](https://docs.databricks.com/optimizations/search-optimization)
- [Full-text search indexes (deprecated)](https://docs.databricks.com/optimizations/full-text-search-indexes)
