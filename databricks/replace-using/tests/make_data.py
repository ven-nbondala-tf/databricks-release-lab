#!/usr/bin/env python3
"""Write the snapshot files for the scenario into data/. Each file is a full snapshot for one store on one day.

    python tests/make_data.py"""
import csv
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")
os.makedirs(OUT, exist_ok=True)

BASE = {
    "S1": {"P1": 40, "P2": 25, "P3": 60, "P4": 10, "P5": 15},
    "S2": {"P1": 30, "P2": 45, "P3": 20, "P4": 35, "P5": 5},
    "S3": {"P1": 12, "P2": 18, "P3": 24, "P4": 30, "P5": 36},
}


def write(name, store, day, items):
    with open(os.path.join(OUT, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["store_id", "product_id", "quantity", "snapshot_date"])
        for product, qty in items.items():
            w.writerow([store, product, qty, day])


# Step 1: initial load, three stores on 2026-12-01.
for s, items in BASE.items():
    write(f"step1_{s}_2026-12-01.csv", s, "2026-12-01", items)
# Step 2: a newer snapshot for S1: quantities changed, P5 is missing.
write("step2_S1_2026-12-02.csv", "S1", "2026-12-02", {"P1": 38, "P2": 22, "P3": 55, "P4": 12})
# Step 3: a late, older snapshot for S1 (dated before the step 2 snapshot).
write("step3_S1_2026-11-30_late.csv", "S1", "2026-11-30", {"P1": 99, "P2": 99, "P3": 99, "P4": 99, "P5": 99})
# Step 4: two snapshots for S2 with the same snapshot_date but different quantities.
write("step4_S2_2026-12-03_a.csv", "S2", "2026-12-03", {"P1": 31, "P2": 46, "P3": 21, "P4": 36, "P5": 6})
write("step4_S2_2026-12-03_b.csv", "S2", "2026-12-03", {"P1": 77, "P2": 77, "P3": 77, "P4": 77, "P5": 77})
# Step 5: a snapshot for a new store.
write("step5_S4_2026-12-03.csv", "S4", "2026-12-03", {"P1": 8, "P2": 9, "P3": 10})
print(sorted(os.listdir(OUT)))
