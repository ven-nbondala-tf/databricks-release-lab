#!/usr/bin/env python3
"""Run the five steps on a standalone streaming table with a REPLACE USING flow and print the target after each step.

    python tests/run_replace.py [table name] [folder]

Needs DATABRICKS_HOST, DATABRICKS_TOKEN, WAREHOUSE_ID and CATALOG in the environment."""
import sys

import lab

name = sys.argv[1] if len(sys.argv) > 1 else "inventory"
folder = sys.argv[2] if len(sys.argv) > 2 else "replace/"
T = f"{lab.SCHEMA}.{name}"
SRC = f"{lab.VOLUME_PATH}/{folder}"
CREATE = f"""CREATE OR REFRESH STREAMING TABLE {T}
FLOW REPLACE USING (store_id) SEQUENCE BY snapshot_date BY NAME
SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date
FROM STREAM read_files('{SRC}', format => 'csv', header => true)"""

STEPS = [
    ("Step 1: initial load, three stores", ["step1_S1_2026-12-01.csv", "step1_S2_2026-12-01.csv", "step1_S3_2026-12-01.csv"]),
    ("Step 2: new snapshot for S1, quantities changed, P5 missing", ["step2_S1_2026-12-02.csv"]),
    ("Step 3: late, older snapshot for S1 (2026-11-30)", ["step3_S1_2026-11-30_late.csv"]),
    ("Step 4: two snapshots for S2 with the same date, different quantities", ["step4_S2_2026-12-03_a.csv", "step4_S2_2026-12-03_b.csv"]),
    ("Step 5: a snapshot for a new store S4", ["step5_S4_2026-12-03.csv"]),
]
lab.run(f"DROP TABLE IF EXISTS {T}", show=False)
for i, (label, files) in enumerate(STEPS):
    for f in files:
        lab.upload(f, folder)
    st, _, _, err = lab.run(CREATE, show=False)
    print(f"\n=== {label}: files {files}; refresh {st} {err or ''}")
    lab.table(f"SELECT store_id, product_id, quantity, snapshot_date FROM {T} ORDER BY store_id, product_id, quantity", f"{name} after step {i + 1}")
