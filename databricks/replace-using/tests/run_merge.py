#!/usr/bin/env python3
"""The same five steps with a hand-written MERGE, plus the naive MERGE that most people write first.

    python tests/run_merge.py"""
import lab

T = f"{lab.SCHEMA}.inventory_merge"
N = f"{lab.SCHEMA}.inventory_merge_naive"
SRC = f"{lab.VOLUME_PATH}/merge/"
FULL = f"""MERGE INTO {T} AS t
USING (
  SELECT s.store_id, s.product_id, s.quantity, s.snapshot_date
  FROM (
    SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date
    FROM read_files('{{file}}', format => 'csv', header => true)
  ) s
  LEFT JOIN (SELECT store_id, MAX(snapshot_date) AS newest FROM {T} GROUP BY store_id) m
    ON s.store_id = m.store_id
  WHERE m.newest IS NULL OR s.snapshot_date > m.newest
) AS s
ON t.store_id = s.store_id AND t.product_id = s.product_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
WHEN NOT MATCHED BY SOURCE AND t.store_id IN ({{stores}}) AND t.snapshot_date < DATE'{{day}}' THEN DELETE"""
NAIVE = f"""MERGE INTO {N} AS t
USING (SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date
       FROM read_files('{{file}}', format => 'csv', header => true)) AS s
ON t.store_id = s.store_id AND t.product_id = s.product_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *"""
STEPS = [
    ("Step 1", [("step1_S1_2026-12-01.csv", "'S1'", "2026-12-01"), ("step1_S2_2026-12-01.csv", "'S2'", "2026-12-01"), ("step1_S3_2026-12-01.csv", "'S3'", "2026-12-01")]),
    ("Step 2", [("step2_S1_2026-12-02.csv", "'S1'", "2026-12-02")]),
    ("Step 3 (late snapshot)", [("step3_S1_2026-11-30_late.csv", "'S1'", "2026-11-30")]),
    ("Step 4 (same date twice)", [("step4_S2_2026-12-03_a.csv", "'S2'", "2026-12-03"), ("step4_S2_2026-12-03_b.csv", "'S2'", "2026-12-03")]),
    ("Step 5 (new store)", [("step5_S4_2026-12-03.csv", "'S4'", "2026-12-03")]),
]
for t in (T, N):
    lab.run(f"CREATE OR REPLACE TABLE {t} (store_id STRING, product_id STRING, quantity INT, snapshot_date DATE)", show=False)
for i, (label, files) in enumerate(STEPS):
    for f, store, day in files:
        lab.upload(f, "merge/")
        path = SRC + f
        st, _, _, err = lab.run(FULL.format(file=path, stores=store, day=day), show=False)
        st2, _, _, err2 = lab.run(NAIVE.format(file=path), show=False)
        print(f"{label} {f}: full MERGE {st} {err or ''}; naive MERGE {st2} {err2 or ''}")
    lab.table(f"SELECT store_id, product_id, quantity, snapshot_date FROM {T} ORDER BY store_id, product_id", f"FULL MERGE after {label}")
    lab.table(f"SELECT store_id, product_id, quantity, snapshot_date FROM {N} ORDER BY store_id, product_id", f"NAIVE MERGE after {label}")
