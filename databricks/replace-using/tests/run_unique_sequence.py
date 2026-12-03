#!/usr/bin/env python3
"""Two snapshots for the same store with the same date: does a sequence that is unique per file avoid the duplicates?

    python tests/run_unique_sequence.py

Variant A sequences by the file's modification time (a timestamp). Variant B sequences by the date plus a file suffix, in one
string column. Each variant loads snapshot a, refreshes, loads snapshot b, refreshes."""
import lab

VARIANTS = {
    "inventory_seq_timestamp": "_metadata.file_modification_time AS snapshot_seq",
    "inventory_seq_date_file": "CONCAT(CAST(snapshot_date AS STRING), '-', regexp_extract(_metadata.file_name, '_([a-z])[.]csv$', 1)) AS snapshot_seq",
}
for name, seq in VARIANTS.items():
    T = f"{lab.SCHEMA}.{name}"
    folder = f"{name}/"
    create = f"""CREATE OR REFRESH STREAMING TABLE {T}
FLOW REPLACE USING (store_id) SEQUENCE BY snapshot_seq BY NAME
SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date, {seq}
FROM STREAM read_files('{lab.VOLUME_PATH}/{folder}', format => 'csv', header => true)"""
    lab.run(f"DROP TABLE IF EXISTS {T}", show=False)
    for f in ("step4_S2_2026-12-03_a.csv", "step4_S2_2026-12-03_b.csv"):
        lab.upload(f, folder)
        st, _, _, err = lab.run(create, show=False)
        print(f"\n{name}: after {f}: refresh {st} {err or ''}")
        lab.table(f"SELECT store_id, product_id, quantity, snapshot_date, snapshot_seq FROM {T} ORDER BY store_id, product_id, quantity", name)
