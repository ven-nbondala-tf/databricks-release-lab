#!/usr/bin/env python3
"""VACUUM test on <catalog>.storage_demo.vacuum_test: count the files VACUUM would remove, vacuum, and count again.

    python tests/vacuum_check.py"""
import common as c

T = f"{c.CATALOG}.storage_demo.vacuum_test"
for _ in range(2):
    c.sql(f"INSERT OVERWRITE {T} SELECT id, uuid() AS note FROM range(400000)")


def dry():
    st, cols, rows, err = c.sql(f"VACUUM {T} DRY RUN")
    return len(rows), c.mask(err or "")


def detail():
    st, cols, rows, err = c.sql(f"DESCRIBE DETAIL {T}")
    d = dict(zip(cols, rows[0]))
    return d["numFiles"], d["sizeInBytes"]


print("active files, size before VACUUM:", detail())
print("files VACUUM DRY RUN would remove:", dry())
print("VACUUM:", c.sql(f"VACUUM {T}")[0])
print("active files, size after VACUUM:", detail())
print("files VACUUM DRY RUN would remove now:", dry())
