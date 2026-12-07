#!/usr/bin/env python3
"""Equal sequence values in different batches: load snapshot a, refresh, load snapshot b with the same date, refresh.

    python tests/run_equal_batches.py"""
import lab

T = f"{lab.SCHEMA}.inventory_equal"
SRC = f"{lab.VOLUME_PATH}/equal/"
CREATE = f"""CREATE OR REFRESH STREAMING TABLE {T}
FLOW REPLACE USING (store_id) SEQUENCE BY snapshot_date BY NAME
SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date
FROM STREAM read_files('{SRC}', format => 'csv', header => true)"""
lab.run(f"DROP TABLE IF EXISTS {T}", show=False)
for f in ("step4_S2_2026-12-03_a.csv", "step4_S2_2026-12-03_b.csv"):
    lab.upload(f, "equal/")
    st, _, _, err = lab.run(CREATE, show=False)
    print(f"\nafter {f}: refresh {st} {err or ''}")
    lab.table(f"SELECT store_id, product_id, quantity, snapshot_date FROM {T} ORDER BY store_id, product_id, quantity", "inventory_equal")
