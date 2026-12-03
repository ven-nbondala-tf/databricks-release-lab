# REPLACE USING flows: fact sheet

Fetched 2026-12-02 from learn.microsoft.com (Azure Databricks docs). Base: https://learn.microsoft.com/en-us/azure/databricks
Short names: CONCEPT = /ldp/flows-replace-using (last updated 2026-12-01); STANDALONE = /sql/mv-st/streaming#replace-using (section "Apply partial snapshot replacement with REPLACE USING flows"); CREATE-ST = /sql/language-manual/sql-ref-syntax-ddl-create-streaming-table (updated 2026-12-02); CREATE-FLOW = /ldp/developer/ldp-sql-ref-create-flow (2026-12-01); PY-REPLACE = /ldp/developer/ldp-python-ref-replace-flow (2026-12-02); PY-TABLE = /ldp/developer/ldp-python-ref-table (2026-12-01); STANDALONE-REQ = /sql/mv-st/compute; AUTO-CDC = /ldp/cdc; MERGE = /sql/language-manual/delta-merge-into.

## 1. Release status

| Fact | Value | URL |
|---|---|---|
| Entry title | "REPLACE USING flows are now generally available" | /release-notes/product/2026/december |
| Date | December 1, 2026 | same |
| Exact text | "REPLACE USING flows are now generally available in Lakeflow pipelines and for standalone streaming tables defined in SQL. REPLACE USING flows require Databricks Runtime 18.2 and above." | same |
| Rest of entry | "Use a REPLACE USING flow when your source is a series of partial snapshots keyed by column. On each update, the flow replaces target rows that match the specified key columns and leaves other rows unchanged. A SEQUENCE BY column orders the updates, so the highest sequence for a key wins, even when updates arrive out of order." Links to CONCEPT and STANDALONE. | same |
| Release note caveat | "Releases are staged. Your Azure Databricks account might not be updated until a week or more after the initial release date." | same |
| Status on pages | No page says Beta or Preview for REPLACE USING. Only the release note states GA. | NOT FOUND on concept page |

## 2. Syntax (verbatim from the pages)

| Form | Code | URL |
|---|---|---|
| SQL inline | `CREATE STREAMING TABLE payments_current`<br>`FLOW REPLACE USING (payment_id) SEQUENCE BY payment_date BY NAME`<br>`SELECT payment_id, booking_id, status, payment_date`<br>`FROM STREAM(samples.wanderbricks.payments);` | CONCEPT |
| SQL long form | `CREATE STREAMING TABLE payments_current;`<br>`CREATE FLOW payments_flow AS`<br>`INSERT INTO payments_current BY NAME`<br>`REPLACE USING (payment_id) SEQUENCE BY payment_date`<br>`SELECT payment_id, booking_id, status, payment_date`<br>`FROM STREAM(samples.wanderbricks.payments);` | CONCEPT, CREATE-FLOW example 3 (target there is payments_latest, flow payments_replace_flow) |
| SQL standalone | `CREATE OR REFRESH STREAMING TABLE payments_current`<br>`FLOW REPLACE USING (payment_id) SEQUENCE BY payment_date BY NAME`<br>`SELECT payment_id, booking_id, status, payment_date`<br>`FROM STREAM(samples.wanderbricks.payments);` | STANDALONE, CREATE-ST |
| Grammar CREATE STREAMING TABLE | `{ REPLACE USING ( column_name [, ...] ) SEQUENCE BY sequence_column BY NAME query }` (flow alternative after `FLOW`; siblings: `AUTO CDC auto_cdc_flow_spec`, `REPLACE WHERE predicate BY NAME query`) | CREATE-ST |
| Grammar CREATE FLOW | `INSERT [ONCE] INTO target_table BY NAME [ replace_using_spec \| REPLACE WHERE condition ] query` with `replace_using_spec: REPLACE USING ( column_name [, ...] ) SEQUENCE BY sequence_column` | CREATE-FLOW |
| Python in table decorator | `from pyspark import pipelines as dp`<br>`@dp.table(name="payments_current", replace_using=["payment_id"], sequence_by="payment_date")`<br>`def payments_current():`<br>`  return spark.readStream.table("samples.wanderbricks.payments")` | CONCEPT, PY-TABLE |
| Python replace_flow | `from pyspark import pipelines as dp`<br>`dp.create_streaming_table("payments_current")`<br>`@dp.replace_flow(target="payments_current", replace_using=["payment_id"], sequence_by="payment_date")`<br>`def payments_flow():`<br>`  return spark.readStream.table("samples.wanderbricks.payments")` | CONCEPT |
| Python replace_flow signature | `@dp.replace_flow(target = "<target-table-name>", replace_using = ["<key-column>", "<key-column>"], sequence_by = "<sequence-column>", name = "<flow-name>", # optional, defaults to function name  comment = "<comment>", # optional  spark_conf = {...}) # optional`; `dp.create_streaming_table("<target-table-name>") # Required only if the target table doesn't exist.` | PY-REPLACE |
| Python params | target: str, required. replace_using: list, required, "Specify at least one column. Key columns can't be repeated, and each key column's type must be sortable." sequence_by: str or Column, required. | PY-REPLACE |
| Python in @dp.table | "replace_using: ... which defines the table's query as a REPLACE USING flow. ... Requires a streaming source and sequence_by." "sequence_by: ... Required whenever replace_using is set." | PY-TABLE |
| Python with expectation | `@dp.table(name="bookings_validated", replace_using=["booking_id"], sequence_by="booking_update_id")` + `@dp.expect_or_drop("positive_amount", "total_amount > 0")` | CONCEPT |
| Multi-key SQL | `FLOW REPLACE USING (property_id, booking_id) SEQUENCE BY booking_update_id BY NAME` | CONCEPT |
| BY NAME | "BY NAME is required in SQL. It matches columns by name rather than position." | CONCEPT |
| Python decorator name | Both `dp.*` (from pyspark import pipelines as dp). No dlt.* shown. Standalone Python for REPLACE USING: NOT FOUND (STANDALONE says "Define the flow in SQL"). | CONCEPT, STANDALONE |

## 3. What "replaces matching rows" means; missing rows

| Question | Answer (quote) | URL |
|---|---|---|
| Definition | "They replace all rows that match the specified key columns and leave the rest of the table unchanged." | CONCEPT |
| Key absent from the new update | Left untouched. Table row: "Untouched, because the key isn't present in this update". Text: "Keys not present in an update are left untouched." | CONCEPT |
| Rows of a key present in the target but missing from a new snapshot for that key | Not deleted by name, but a quote that says it directly is NOT FOUND. Worked example: region 1 had iOS, Android, desktop... all three rows had updates. Closest: "replaces all rows that match the specified key columns". Inference (not stated): the replacement is of the key's full row set; a key's row absent from the new set for that key is not retained if the higher-sequence batch replaces the key. The pages do not show a case where the new snapshot has fewer rows for a key than the target. Must be tested. | CONCEPT (example), open question |
| Deletes at all | No delete semantics described. "It doesn't require a primary key." "REPLACE USING overwrites only the data that has a match in the incoming data, leaving all other data untouched." Contrast: AUTO CDC FROM SNAPSHOT "treats keys that are absent from the snapshot as deleted". | CONCEPT, AUTO-CDC |
| Worked example result | Region 2 untouched. Region 1 rows replaced (seq 2 > seq 1). Region 3: "Added. The seq 1 row for region 3 isn't added, because only the highest sequence for a key is applied." | CONCEPT |
| Null keys | "If a key column can be null, REPLACE USING matches null to null rather than skipping the row." | CONCEPT |

## 4. SEQUENCE BY

| Aspect | Documented behaviour | URL |
|---|---|---|
| Required? | Yes. "You must specify at least one key column and exactly one SEQUENCE BY column." Python: "required whenever replace_using is set." | CONCEPT, PY-TABLE |
| Per key? | Yes. "For each key, the highest sequence wins: a lower-sequence row doesn't overwrite a higher one already in the target." | CONCEPT, PY-REPLACE |
| Late/older rows | "A row is applied to a key only if its sequence is greater than the sequence already stored for that key, so a late or replayed row that is older than the current value is ignored." | CONCEPT |
| Within one update, several versions of a key | "only the highest sequence for a key is applied" and "Dropping happens before deduplication, so the flow keeps the latest valid version for the key." | CONCEPT |
| Equal sequence | "Rows that share the same key and the same sequence are appended rather than replaced." Table: "Two rows with the same key and the same sequence are both kept, which results in duplicate rows for that key." Recommends "a sequence that strictly increases per key version, such as a timestamp, version number, or log offset." | CONCEPT |
| Ties example | Sequence by booking_update_id not updated_at "because several updates to the same booking can share a timestamp. Rows that tie on the sequence are appended rather than replaced". | CONCEPT |
| Equal to stored sequence (replay of same seq in a later batch) | NOT FOUND explicitly. Rule says applied only if "greater", so presumably not replaced; not stated. | open question |
| NULL sequence | "Use a non-null sequence." Reason: "A null sequence can lead to undefined behavior." | CONCEPT |
| Type | Single column or Column expression (Python). Sortable types for keys; sequence type constraints NOT FOUND. | PY-REPLACE |
| Dropped by expectation | "Because a dropped row sets no sequence floor, a later valid update still lands even if its sequence is lower than the dropped row's." | CONCEPT |

## 5. Source requirements

| Item | Fact | URL |
|---|---|---|
| Streaming only | "The source must be a streaming source. REPLACE USING rejects a non-streaming source." Python: "@dp.replace_flow rejects a non-streaming source." | CONCEPT, PY-REPLACE |
| Not batch | "Reading from a non-streaming source, such as spark.range()" unsupported. REPLACE WHERE is the batch option. | CONCEPT |
| ONCE | "ONCE can't be used with REPLACE USING, which requires a streaming source." | CREATE-FLOW |
| Auto Loader / volume | NOT FOUND. All examples read `samples.wanderbricks.*` tables via STREAM() / readStream.table. Intro mentions "files reloaded when their contents change". | CONCEPT |
| One snapshot per key per micro-batch | NOT FOUND as a rule; text says only the highest sequence per key in an update is applied. | CONCEPT |
| Allowed query ops | Projection, WHERE, scalar expressions, SELECT DISTINCT, LIMIT, EXPLODE/POSEXPLODE, UNION ALL of two streaming sources, stream-static inner and left outer joins (stream on left), stream-stream inner joins. Time windows need a watermark; stream-stream outer joins need watermark plus time-range condition. | CONCEPT |
| Not allowed | Aggregations (SUM, COUNT, GROUP BY); window functions other than time-based windows (ROW_NUMBER even with watermark); ORDER BY; INTERSECT/EXCEPT; UNION mixing streaming and non-streaming; non-streaming source; full and right outer stream-static joins. | CONCEPT |

## 6. Runtime, channel, where it runs

| Item | Fact | URL |
|---|---|---|
| Runtime | "REPLACE USING flows run on Databricks Runtime 18.2 and above, on classic or serverless compute. Databricks recommends Unity Catalog." | CONCEPT |
| Same in | CREATE-ST, CREATE-FLOW ("REPLACE USING flows require Databricks Runtime 18.2 and above."), PY-REPLACE, release note | respective |
| Channel/preview setting | NOT FOUND for REPLACE USING. STANDALONE: "Streaming tables always run on the latest Databricks SQL runtime version. The pipelines.channel table property ... is no longer supported and has no effect." | STANDALONE |
| Error text if too old | NOT FOUND | none |
| Lakeflow pipelines | Yes, SQL (inline FLOW REPLACE USING or CREATE FLOW ... INSERT INTO ... REPLACE USING) and Python (@dp.table, @dp.replace_flow). Classic or serverless. | CONCEPT |
| Standalone streaming tables | Yes, SQL only. "The standalone CREATE FLOW statement is a Lakeflow pipeline construct and isn't used for standalone streaming tables." "Standalone streaming tables run on system-managed serverless pipelines and require Databricks Runtime 18.2 and above. You don't choose between classic and serverless compute." | STANDALONE |
| SQL warehouse | Standalone STs can be created from a SQL warehouse ("any Unity Catalog-enabled SQL warehouse, including a classic SQL warehouse") or a notebook on serverless general compute (needs "Databricks Runtime 18.1 or above" per that page, versus 18.2 for REPLACE USING). | STANDALONE-REQ, STANDALONE |
| Python standalone | Release note says "standalone streaming tables defined in SQL". Python REPLACE USING on standalone: NOT FOUND. | release note |
| Free Edition | NOT FOUND (must test) | none |

Disagreement to note: serverless general compute for standalone requires "Databricks Runtime 18.1 or above" (STANDALONE-REQ) while REPLACE USING needs 18.2 (STANDALONE). Not a contradiction, but the stricter bound applies.

## 7. Target table, permissions, limits, full refresh

| Item | Fact | URL |
|---|---|---|
| Target | Streaming table. "The target table must be created within the pipeline." | CONCEPT |
| Single flow | "REPLACE USING supports a single flow per target table. Combining REPLACE USING with another flow type on the same target isn't supported." Also not with ONCE or AUTO CDC INTO. | CONCEPT, CREATE-FLOW |
| Keys | At least one; no repeats; types sortable; atomic types (integers, strings, dates) OK; "MAP and VARIANT can't be keys." No primary key required. | CONCEPT |
| Schema | NOT FOUND beyond BY NAME column matching. | none |
| Expectations | warn and fail behave as on other flows; drop: dropped row "doesn't replace, delete, or modify matching keys"; "If every incoming row for a key is dropped, the key's existing rows are left untouched." | CONCEPT |
| Permissions (standalone) | Owner needs SELECT on base tables, USE CATALOG/USE SCHEMA on source and target, CREATE TABLE on target schema. Refresh: owner, or SELECT and MANAGE on the streaming table. Pipeline-specific permissions for REPLACE USING: NOT FOUND. | STANDALONE-REQ |
| Full refresh, REPLACE USING specific | NOT FOUND. Generic: "Full refreshes re-process all data available in the source with the latest definition. ... the full refresh truncates the existing data." | /sql/mv-st/streaming |
| Known issues | None listed beyond Limitations. | CONCEPT |

## 8. Comparison with AUTO CDC and MERGE

| Topic | REPLACE USING | AUTO CDC / FROM SNAPSHOT | MERGE INTO |
|---|---|---|---|
| Source | "a series of partial snapshots keyed by column" | AUTO CDC: "a change data capture (CDC) feed with explicit insert, update, and delete operations, or you need slowly changing dimension (SCD) Type 2 history" and "requires a true primary key" (CONCEPT). FROM SNAPSHOT: "determines changes in source data by comparing in-order snapshots" (AUTO-CDC) | Batch statement with ON condition; DELETE via WHEN MATCHED / WHEN NOT MATCHED BY SOURCE (MERGE) |
| Key requirement | "doesn't require a primary key" | true primary key | ON condition; fails with DELTA_MULTIPLE_SOURCE_ROW_MATCHING_TARGET_ROW_IN_MERGE when more than one source row matches a target row (MERGE) |
| Absent keys | untouched | FROM SNAPSHOT: "treats keys that are absent from the snapshot as deleted at the snapshot version" (AUTO-CDC) | Only deleted if you write a clause for it |
| Ordering | SEQUENCE BY, highest wins, equal sequence appended | sequencing / SCD logic (AUTO-CDC) | None built in |
| Third option | REPLACE WHERE: "snapshot ... recompute and overwrite a range of the target table selected by a predicate ... as a batch operation. It doesn't require a primary key." | | |
| MERGE comparison on REPLACE USING pages | NOT FOUND. No comparison table with MERGE exists on the pages; MERGE column is from MERGE page only (https://learn.microsoft.com/en-us/azure/databricks/sql/language-manual/delta-merge-into) | | |

URLs: AUTO-CDC https://learn.microsoft.com/en-us/azure/databricks/ldp/cdc (2026-11-11), MERGE as above.

## Open questions

1. Does a key row in the target that is absent from a newer, higher-sequence batch for the same key get removed? Pages say "replaces all rows that match the specified key columns" but give no explicit quote or example with fewer rows. Test it.
2. Replay of an equal sequence in a later micro-batch: replaced, ignored or appended?
3. Auto Loader streaming read from a volume as source: not documented, test.
4. Free Edition support (serverless, DBR 18.2): test.
5. Error text on Runtime below 18.2, behaviour of full refresh, sequence column type rules, and Python REPLACE USING on standalone streaming tables: NOT FOUND.
6. Pipeline channel/preview setting: NOT FOUND (standalone STs ignore pipelines.channel).
