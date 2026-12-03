# REPLACE USING test results

Run on 2026-12-02 (UTC) with a serverless SQL warehouse for the standalone tables and a serverless Lakeflow pipeline. Source files are in `data/`, the statements in `sql/`, the output of each run in `tests/*_output.txt`.

## Does it run here
Yes. A standalone streaming table with `FLOW REPLACE USING (store_id) SEQUENCE BY snapshot_date BY NAME` over `STREAM read_files(<volume folder>, format => 'csv', header => true)` was created and refreshed on a SQL warehouse. The docs show only table sources (`samples.wanderbricks.payments`); a volume as the source works too.

## The five steps (standalone streaming table, `replace_output.txt`)
| Step | Result |
|---|---|
| 1. Snapshots for S1, S2, S3 (2026-12-01) | 15 rows, 5 products per store |
| 2. New S1 snapshot (2026-12-02), quantities changed, P5 missing | S1 has 4 rows with the new quantities. S1 P5 is deleted. S2 and S3 unchanged. 14 rows |
| 3. Late S1 snapshot (2026-11-30, quantity 99) | Ignored, target unchanged. 14 rows |
| 4. Two S2 snapshots, same date (2026-12-03), different quantities (31 and 77 for P1) | Both appended. S2 has 10 rows, two per product. 19 rows |
| 5. S4 snapshot (2026-12-03) | 3 rows added. 22 rows |

Missing row: deleted, because the flow replaces all rows stored for the key. The docs do not say this explicitly. They say REPLACE USING replaces "all rows that match the specified key columns and leave the rest of the table unchanged" and show no example with a missing row.

Late snapshot: ignored, as the docs say ("a late or replayed row that is older than the current value is ignored").

Equal sequence: appended, as the docs say. The docs do not say what happens when the equal sequence arrives in a later batch. Tested in `equal_batches_output.txt`: snapshot a then snapshot b with the same date in two separate refreshes gives 10 rows, the same as one batch.

Unique sequence (`unique_sequence_output.txt`): two S2 snapshots with the same date, loaded in two refreshes, with a sequence that is unique per file. `_metadata.file_modification_time` as the sequence: the second snapshot replaced the first, 5 S2 rows. The date plus a file suffix in one string column (`2026-12-03-a`, `2026-12-03-b`): the same, 5 rows. A string sequence works.

## In a pipeline (`pipeline_output.txt`)
A serverless pipeline with `inventory_raw`, `inventory_replace` (REPLACE USING) and `inventory_cdc` (AUTO CDC, KEYS (store_id, product_id), SEQUENCE BY snapshot_date, SCD type 1). Five updates, one per step, on the current channel. All five updates completed. `inventory_replace` matched the standalone table at every step (14, 14, 19, 22 rows after steps 2 to 5).

## AUTO CDC (same pipeline)
- Step 2: S1 P5 stays with its old date (15 rows). AUTO CDC has no signal that the row is missing from the snapshot.
- Step 3: the late snapshot is ignored.
- Step 4: one row per key (5 S2 rows), with the values of the first file (31 for P1). The second file with the same sequence did not replace it.
- Step 5: S4 added (18 rows).
AUTO CDC FROM SNAPSHOT, which treats absent keys as deleted, was not tested. It compares a snapshot of the whole table, which does not fit one file per store.

## MERGE (`merge_output.txt`, first attempt in `merge_first_attempt_output.txt`)
- Naive MERGE (match on store and product, update, insert; 6 lines): step 2 keeps S1 P5; step 3 overwrites S1 with the late values (99 for all five products, dated 2026-11-30); step 4 the second file wins (77). 18 rows at the end.
- Complete MERGE (15 lines, with a guard that only takes a snapshot newer than the stored date for the store, a delete branch for missing rows, and the store and date passed in for each file): matches REPLACE USING for steps 2, 3 and 5, and keeps the first file for step 4 (5 S2 rows, P1 = 31). 17 rows at the end.
- First attempt at the complete MERGE: the delete branch was `WHEN NOT MATCHED BY SOURCE AND t.store_id IN ('S1') THEN DELETE`. The late snapshot was filtered out of the source by the guard, so every S1 row counted as missing and was deleted. After step 3 the table had no S1 rows (10 rows). The fix is `AND t.snapshot_date < DATE'<snapshot date>'`.

## Lines of code
REPLACE USING 7 statement lines; AUTO CDC 6 lines plus a 3 line staging table; complete MERGE 15 lines; naive MERGE 6 lines.

## Not done
- Runtime too old: not triggered. Serverless and the SQL warehouse run a runtime that supports the flow, and a runtime cannot be chosen on them. The docs give no error text.
- Python on a pipeline was not run; the Python example in the article is from the docs.
- A batch source, a MAP or VARIANT key, a null sequence and a null key were not tested; the article states them as documented limits.
- Full refresh was not tested.

## Differences from the docs
- The docs say nothing about a row that is missing from a newer snapshot for a key. The test shows it is deleted.
- The docs show table sources only. A volume with `read_files` works.
- The docs say nothing about an equal sequence in a later batch. The test shows it is appended too.
- `pipelines.channel` was left at CURRENT and the flow ran; the docs give no channel requirement.
