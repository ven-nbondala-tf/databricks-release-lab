#!/usr/bin/env python3
"""Step 2: list what exists in the system catalog and whether each table can be queried, with its row count.

    python tests/probe.py > tests/probe_output.txt"""
import common as c

st, _, schemas, err = c.sql("SHOW SCHEMAS IN system")
print("SHOW SCHEMAS IN system:", st, c.mask(err or ""))
names = [r[0] for r in schemas if r[0] != "information_schema"]
print("schemas:", ", ".join(names))
for s in names:
    st, _, tables, err = c.sql(f"SHOW TABLES IN system.{s}")
    if st != "SUCCEEDED":
        print(f"\n[{s}] SHOW TABLES failed: {c.mask(err)}")
        continue
    print(f"\n[{s}] {len(tables)} objects")
    for t in tables:
        name = t[1]
        st, _, rows, err = c.sql(f"SELECT COUNT(*) FROM system.{s}.{name}", wait="30s")
        print(f"  system.{s}.{name:42} {('rows=' + rows[0][0]) if st == 'SUCCEEDED' and rows else 'FAILED ' + c.mask((err or '')[:120])}")
