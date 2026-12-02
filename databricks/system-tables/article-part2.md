Title: Find the Databricks Tables Using Your Storage

Subtitle: Use the Databricks table metrics history system table to find your largest tables, track storage growth and spot tables to clean up.

SEO title: Find the Databricks Tables Using Your Storage
SEO description: Use the Databricks table metrics history system table to find your largest tables, track storage growth and spot tables to clean up.
Suggested slug: find-databricks-tables-using-your-storage-table-metrics-history
Tags: Databricks, Data Engineering, System Tables, Delta Lake, Cost Optimization

---

Storage grows quietly in Databricks. A table that nobody reads can sit in your account for months while its size keeps counting toward your storage cost. The table metrics history system table, `system.storage.table_metrics_history`, records the daily storage size of your Unity Catalog managed tables, and it became generally available on November 25, 2026. This guide uses it to find the largest tables, track growth, split storage by team and find tables to look at. This is Part 2 of a series on system tables, and the complete code for this guide is on GitHub: [databricks/system-tables](https://github.com/ven-nbondala-tf/databricks-release-lab/tree/main/databricks/system-tables).

[VIDEO: add the YouTube link here]
Caption: A short walkthrough of the storage queries.

## What is the table metrics history system table

The table metrics history system table has one row per table per day with the size of its data. You use it to attribute storage cost and to find tables to clean up.

- The table is `system.storage.table_metrics_history`, and it is generally available since November 25, 2026.
- It covers Unity Catalog managed tables, materialized views and streaming tables. Foreign tables and Hive metastore tables are not included.
- It collects data once a day by default, and each collection adds a row for every table, even a table that did not change.
- It keeps 13 months of history.
- The size is computed by serverless jobs that Databricks runs for you, and you are not charged for them. Without serverless compute, the storage columns are NULL.

## When to use it

Use it to answer account-wide storage questions: which tables are the largest, which ones grew, who owns the storage and what you can remove. It is the right source for a monthly storage review or for chargeback by team.

Use a table's own details when you need the size right now, for example `DESCRIBE DETAIL` for one table. The system table is a daily snapshot, so it does not show a change from the last few hours. It also has no column for when a table was last read. The clean-up step below uses lineage as a stand-in.

## Prerequisites

- Unity Catalog with the `system.storage` schema enabled, and `SELECT` on it. See [Part 1](ARTICLE_PART1_LINK_HERE) for the grants.
- Tables that are managed tables, materialized views or streaming tables.
- Serverless compute available in the account, because Databricks uses it to calculate the sizes.
- Read access to `system.access.table_lineage` for the clean-up step, and to `system.information_schema.table_tags` for the team step.

## Step-by-step guide

The queries read the latest snapshot unless they say otherwise. Every query returns at most ten rows.

**Step 1: Look at the columns**

Start with what each row holds. These are the main columns.

| Column | What it holds |
|---|---|
| `snapshot_date` | The day the row describes |
| `catalog_name`, `schema_name`, `table_name`, `table_id` | The table |
| `table_type` | `MANAGED_TABLE`, `MATERIALIZED_VIEW` or `STREAMING_TABLE` |
| `table_owner` | The owner of the table |
| `active_bytes`, `active_files` | The data a query reads today |
| `table_creation_time`, `table_dropped_time` | Creation and, for a dropped table, drop time |
| `predictive_optimization_enabled` | Whether predictive optimization runs on the table |
| `vacuumable_bytes`, `time_travel_bytes`, `total_bytes` | Storage that VACUUM could free, storage kept for time travel and the total |
| `record_generation_time` | When the snapshot row was generated |

Shallow clones show `active_bytes` of 0. `total_bytes`, `total_files` and `metric_type` are NULL unless the account is in the Private Preview for total storage metrics. In our test, `vacuumable_bytes` and `time_travel_bytes` were NULL too.

**Step 2: Find the 10 largest tables**

Filter to the latest snapshot and exclude dropped tables. Without the snapshot filter you count each table once per day.

```sql
SELECT CONCAT_WS('.', catalog_name, schema_name, table_name) AS table, table_type,
       ROUND(active_bytes / 1e6, 2) AS active_mb, active_files
FROM system.storage.table_metrics_history
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND table_dropped_time IS NULL
ORDER BY active_bytes DESC
LIMIT 10;
```

[image: part2-01-largest-tables.png | Caption: The ten largest tables in the latest snapshot. | Alt: A query on table_metrics_history for the latest snapshot, and its result: ten tables with table type, size in megabytes and number of files. The largest table is under half a megabyte.]

**Step 3: Track growth over 30 days**

Compare each table's size in the latest snapshot with its size at the start of the window. Keep only tables that are in the latest snapshot, so dropped tables do not appear.

```sql
WITH snap AS (
  SELECT table_id, CONCAT_WS('.', catalog_name, schema_name, table_name) AS table, snapshot_date, active_bytes
  FROM system.storage.table_metrics_history
  WHERE snapshot_date >= date_sub(current_date(), 30) AND table_dropped_time IS NULL
),
ends AS (
  SELECT table_id, table,
         MAX_BY(active_bytes, snapshot_date) AS now_bytes,
         MIN_BY(active_bytes, snapshot_date) AS then_bytes,
         MIN(snapshot_date) AS first_seen
  FROM snap GROUP BY table_id, table
  HAVING MAX(snapshot_date) = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
)
SELECT table, first_seen, ROUND(then_bytes / 1e6, 2) AS then_mb, ROUND(now_bytes / 1e6, 2) AS now_mb,
       ROUND((now_bytes - then_bytes) / 1e6, 2) AS growth_mb
FROM ends
ORDER BY now_bytes - then_bytes DESC
LIMIT 10;
```

A table that appeared during the window starts at its first snapshot, so its growth is measured from there. In our test account the tables were small and almost none grew, so the growth column is close to zero. On an account with real data, the tables at the top are the ones to look at first.

**Step 4: Split storage by catalog and schema**

Group the latest snapshot to see which areas hold the data.

```sql
SELECT catalog_name, schema_name, COUNT(*) AS tables, ROUND(SUM(active_bytes) / 1e6, 2) AS active_mb
FROM system.storage.table_metrics_history
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND table_dropped_time IS NULL
GROUP BY catalog_name, schema_name
ORDER BY SUM(active_bytes) DESC
LIMIT 10;
```

[image: part2-03-storage-by-catalog-schema.png | Caption: Storage by catalog and schema. | Alt: A query that groups the latest snapshot by catalog and schema, and its result: ten rows with the number of tables and the active megabytes for each schema.]

**Step 5: Split storage by team tag**

Join the tags of each table to attribute storage to a team. Tags that you set with `ALTER TABLE ... SET TAGS ('team' = '<team>')` are in `system.information_schema.table_tags`. See [Databricks Cost Tags](https://medium.com/@nagarajubru/databricks-cost-tags-default-custom-serverless-5058cebd0b8a) for tags in general.

```sql
SELECT COALESCE(t.tag_value, 'untagged') AS team, COUNT(*) AS tables, ROUND(SUM(m.active_bytes) / 1e6, 2) AS active_mb
FROM system.storage.table_metrics_history m
LEFT JOIN system.information_schema.table_tags t
  ON t.catalog_name = m.catalog_name AND t.schema_name = m.schema_name AND t.table_name = m.table_name
 AND t.tag_name = 'team'
WHERE m.snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND m.table_dropped_time IS NULL
GROUP BY COALESCE(t.tag_value, 'untagged')
ORDER BY SUM(m.active_bytes) DESC;
```

[image: part2-04-storage-by-team-tag.png | Caption: Storage by the team tag, with untagged tables grouped. | Alt: A query that joins table tags to the latest snapshot, and its result: one row per team value with the number of tables and the active megabytes. Tables without the tag appear as untagged.]

The `untagged` row shows how much storage has no owner team. Tag the largest tables first.

**Step 6: Find tables to look at**

The system tables have no column for the last time a table was read. As a stand-in, use `system.access.table_lineage`: list large tables that no lineage record shows as a source in the last 90 days. Lineage does not capture every kind of read, so the result is a list of tables to look at, not a list of tables to drop.

```sql
WITH latest AS (
  SELECT catalog_name, schema_name, table_name, table_owner, active_bytes
  FROM system.storage.table_metrics_history
  WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
    AND table_dropped_time IS NULL
),
reads AS (
  SELECT source_table_catalog AS catalog_name, source_table_schema AS schema_name, source_table_name AS table_name,
         MAX(event_time) AS last_read
  FROM system.access.table_lineage
  WHERE source_table_full_name IS NOT NULL AND event_time >= date_sub(current_date(), 90)
  GROUP BY 1, 2, 3
)
SELECT CONCAT_WS('.', l.catalog_name, l.schema_name, l.table_name) AS table, l.table_owner,
       ROUND(l.active_bytes / 1e6, 2) AS active_mb, r.last_read
FROM latest l LEFT JOIN reads r USING (catalog_name, schema_name, table_name)
WHERE r.last_read IS NULL
ORDER BY l.active_bytes DESC
LIMIT 10;
```

[image: part2-05-cleanup-candidates.png | Caption: Tables to look at: large tables with no recorded read in the last 90 days. | Alt: A query that joins the latest snapshot to table lineage, and its result: tables with their owner (masked), size in megabytes and an empty last read column, because no read was recorded.]

Lineage records reads from Databricks compute that it tracks. It does not capture every kind of read, for example a read from an outside tool, and it keeps 395 days at most, so a table read only once a year can look unused. Ask the owner before you drop anything.

**Step 7: Check what VACUUM could free**

The table tracks the size of the current table, that is, the files that the table's current version uses. It does not track the old files that VACUUM removes. Columns such as `vacuumable_bytes` and `time_travel_bytes` are meant to show storage that a table keeps but a query does not read, to help you decide where to run VACUUM or shorten retention. In our account those columns were NULL.

```sql
SELECT CONCAT_WS('.', catalog_name, schema_name, table_name) AS table,
       ROUND(active_bytes / 1e6, 2) AS active_mb, ROUND(vacuumable_bytes / 1e6, 2) AS vacuumable_mb,
       ROUND(time_travel_bytes / 1e6, 2) AS time_travel_mb, ROUND(total_bytes / 1e6, 2) AS total_mb
FROM system.storage.table_metrics_history
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM system.storage.table_metrics_history)
  AND table_dropped_time IS NULL
ORDER BY active_bytes DESC
LIMIT 5;
```

[image: part2-06-vacuumable-and-time-travel.png | Caption: Active, vacuumable, time travel and total sizes. In our test only the active size was filled. | Alt: A query on the latest snapshot, and its result: five tables with the active size in megabytes and empty vacuumable, time travel and total columns.]

In our test, the reclaimable-space columns (`vacuumable_bytes`, `time_travel_bytes`) and the total columns were NULL for every table, so this query showed nothing to free. The docs say the total storage columns are NULL unless the account is in the Private Preview.

## Example: a monthly storage review

Run the largest tables, growth and team queries once a month and keep the results. Start with the `untagged` row: if it holds most of the storage, tag the largest tables before you do anything else. Then read the growth list from the top, and ask each owner whether the growth is expected. Last, run the clean-up query and send the list to the owners. The full example, including the queries and a VACUUM test, is in the [system-tables folder](https://github.com/ven-nbondala-tf/databricks-release-lab/tree/main/databricks/system-tables) of the repository.

We also ran a VACUUM test. We rewrote a table four times so that most of its files were no longer referenced. `VACUUM ... DRY RUN` listed 16 files to remove, and after `VACUUM` it listed none. The table's active files and active bytes were the same before and after, because the files VACUUM removed were old files that the current table did not use. This is the evidence that the table tracks the current table's size, not the old files. The columns that would show the reclaimable space were NULL in our account, so we could not see the change in this table.

## Things to know

- **Update timing.** One snapshot per table per day. A table that you create today appears in the next day's snapshot, and a change that you make today shows after the next collection. The rows carry a `record_generation_time`.
- **Retention.** The table keeps 13 months. The documentation does not say whether the configurable retention setting from Part 1 applies to it.
- **Coverage.** Foreign tables and Hive metastore tables are not included. Tables whose transaction log is in an archive tier cannot be sized. The table is not available in Azure China regions.
- **NULL columns.** `total_bytes`, `total_files` and `metric_type` are NULL without the Private Preview. Filter on `active_bytes` for sizes you can rely on.
- **Dropped tables.** A dropped table keeps its old rows. Filter on `table_dropped_time IS NULL` and on the latest snapshot to get what exists today.
- **Last access.** No system table has a last access column. Lineage is a stand-in, and it does not capture every kind of read.
- **Old files.** The table tracks the current table's size. Files that VACUUM can remove are not in `active_bytes`, and the columns meant to show them were NULL here.

## Best practices

- Filter on the latest `snapshot_date` for a current view, and on a date range for growth.
- Tag tables with a team so storage can be attributed, and review the `untagged` group first.
- Confirm with an owner before you drop a table that looks unused.
- Compare against the same day each month, so growth is not mixed with other changes.
- Use `DESCRIBE DETAIL` for one table when you need today's size.

## Summary

The table metrics history system table gives a daily size for every managed table, materialized view and streaming table, for 13 months. Use it to find the largest tables, watch growth, attribute storage to teams and build a list of tables to look at, and remember that it has no last access column. It is the right source for a monthly storage review, and `DESCRIBE DETAIL` is better for a single table right now.

Which of your tables would you expect at the top of the list?

## References

- [Table metrics history system table](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/table-metrics-history)
- [System tables reference](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/)
- [Lineage system tables](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/lineage)
- [November 2026 release notes](https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/2026/november)
