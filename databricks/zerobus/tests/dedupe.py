#!/usr/bin/env python3
"""Step 3.8: at-least-once delivery. A producer that does not see an acknowledgment must retry, and a retry of records that were
already durable creates duplicates. This script sends a batch, retries the same batch as if the acknowledgment had been lost,
shows the duplicates, and builds a view and a materialized view that remove them on event_id.

    python tests/dedupe.py"""
import events
import zb_common as z

PREFIX = "dedupe"
N = 100
batch = events.make_events(N, PREFIX)

z.sql(f"DELETE FROM {z.TABLE} WHERE event_id LIKE '{PREFIX}-%'")  # start from a clean count on a rerun
with z.scoped_secret():
    for attempt in (1, 2):
        stream = z.new_stream()
        last = None
        for e in batch:
            last = stream.ingest_record_offset(e)
        stream.wait_for_offset(last)
        stream.close()
        print(f"attempt {attempt}: {N} records acknowledged" + ("  (the producer retries because it never saw the first acknowledgment)" if attempt == 1 else ""))
    z.wait_for_rows(f"event_id LIKE '{PREFIX}-%'", 2 * N)

state, rows, _ = z.sql(f"SELECT COUNT(*) AS rows_in_table, COUNT(DISTINCT event_id) AS distinct_events FROM {z.TABLE} WHERE event_id LIKE '{PREFIX}-%'")
print("rows in the table / distinct event ids:", rows)

view = f"{z.TABLE}_deduped"
mv = f"{z.TABLE}_dedup"
select = f"""SELECT * FROM {z.TABLE}
QUALIFY ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY event_time DESC) = 1"""
for label, stmt in (
    ("view", f"CREATE OR REPLACE VIEW {view} AS\n{select}"),
    ("materialized view", f"CREATE OR REPLACE MATERIALIZED VIEW {mv} AS\n{select}"),
):
    state, _, err = z.sql(stmt, wait="50s")
    print(f"create {label}: {state} {z.mask(err or '')}")

for label, name in (("view", view), ("materialized view", mv)):
    state, rows, err = z.sql(f"SELECT COUNT(*), COUNT(DISTINCT event_id) FROM {name} WHERE event_id LIKE '{PREFIX}-%'")
    print(f"{label}: rows / distinct event ids =", rows, z.mask(err or ""))
