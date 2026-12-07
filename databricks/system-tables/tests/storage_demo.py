#!/usr/bin/env python3
"""Create four small demo tables with a team tag, then run the VACUUM test on one of them.

    python tests/storage_demo.py        (needs CATALOG, creates <catalog>.storage_demo)

The tables show up in system.storage.table_metrics_history after the next daily snapshot."""
import common as c

S = f"{c.CATALOG}.storage_demo"


def run(stmt):
    st, cols, rows, err = c.sql(stmt, wait="50s")
    print(f"{st:10} {stmt.splitlines()[0][:100]} {c.mask(err or '')[:160]}")
    return rows


run(f"CREATE SCHEMA IF NOT EXISTS {S}")
for name, team, rows in (("events_big", "growth", 3_000_000), ("orders_small", "finance", 50_000), ("stale_export", "growth", 600_000)):
    run(f"CREATE OR REPLACE TABLE {S}.{name} AS SELECT id, id % 997 AS customer_id, CAST(id * 1.37 AS DECIMAL(12,2)) AS amount, uuid() AS note FROM range({rows})")
    run(f"ALTER TABLE {S}.{name} SET TAGS ('team' = '{team}')")

# VACUUM test: rewrite the table several times so most files are no longer referenced, then vacuum with no retention wait.
T = f"{S}.vacuum_test"
run(f"CREATE OR REPLACE TABLE {T} AS SELECT id, uuid() AS note FROM range(400000)")
run(f"ALTER TABLE {T} SET TAGS ('team' = 'platform')")
for i in range(4):
    run(f"INSERT OVERWRITE {T} SELECT id, uuid() AS note FROM range(400000)")
run(f"ALTER TABLE {T} SET TBLPROPERTIES ('delta.deletedFileRetentionDuration' = 'interval 0 hours', 'delta.logRetentionDuration' = 'interval 0 hours')")
for label in ("before VACUUM",):
    st, cols, rows, err = c.sql(f"DESCRIBE DETAIL {T}")
    d = dict(zip(cols, rows[0]))
    print(label, {k: d.get(k) for k in ("numFiles", "sizeInBytes")})
run(f"VACUUM {T}")
st, cols, rows, err = c.sql(f"DESCRIBE DETAIL {T}")
d = dict(zip(cols, rows[0]))
print("after VACUUM", {k: d.get(k) for k in ("numFiles", "sizeInBytes")})
