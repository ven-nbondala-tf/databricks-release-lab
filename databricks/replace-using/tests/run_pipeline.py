#!/usr/bin/env python3
"""Run the five steps in a Lakeflow pipeline (REPLACE USING and AUTO CDC side by side) and print the tables after each update.

    python tests/run_pipeline.py [CURRENT|PREVIEW]

Creates a serverless pipeline and a workspace notebook from sql/03_pipeline.sql. Delete both with tests/cleanup.py."""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

import common as c
import lab

CHANNEL = sys.argv[1] if len(sys.argv) > 1 else "CURRENT"
SQLFILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sql", "03_pipeline.sql")
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".pipeline.json")


def api(path, body=None, method=None):
    req = urllib.request.Request(c.HOST + path, data=json.dumps(body).encode() if body is not None else None,
                                 method=method or ("POST" if body is not None else "GET"),
                                 headers={"Authorization": "Bearer " + c.TOKEN, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"{}")
        except ValueError:
            return e.code, {"raw": raw[:200].decode(errors="replace")}


me = api("/api/2.0/preview/scim/v2/Me")[1]["userName"]
path = f"/Workspace/Users/{me}/replace_using_pipeline"
code = open(SQLFILE).read().replace("<catalog>", c.CATALOG)
st, r = api("/api/2.0/workspace/import", {"path": path, "language": "SQL", "format": "SOURCE", "overwrite": True,
                                          "content": base64.b64encode(code.encode()).decode()})
print("workspace import:", st, c.mask(json.dumps(r))[:200])
st, r = api("/api/2.0/pipelines", {"name": "replace-using-demo", "catalog": c.CATALOG, "schema": "replace_demo", "serverless": True,
                                    "channel": CHANNEL, "continuous": False, "libraries": [{"notebook": {"path": path}}]})
print("create pipeline:", st, c.mask(json.dumps(r))[:300])
pid = r.get("pipeline_id")
if not pid:
    raise SystemExit("pipeline not created")
json.dump({"pipeline_id": pid, "workspace_path": path}, open(STATE, "w"))
STEPS = [
    ("Step 1: initial load, three stores", ["step1_S1_2026-12-01.csv", "step1_S2_2026-12-01.csv", "step1_S3_2026-12-01.csv"]),
    ("Step 2: new snapshot for S1, P5 missing", ["step2_S1_2026-12-02.csv"]),
    ("Step 3: late, older snapshot for S1", ["step3_S1_2026-11-30_late.csv"]),
    ("Step 4: two snapshots for S2 with the same date", ["step4_S2_2026-12-03_a.csv", "step4_S2_2026-12-03_b.csv"]),
    ("Step 5: a snapshot for a new store S4", ["step5_S4_2026-12-03.csv"]),
]
for i, (label, files) in enumerate(STEPS):
    for f in files:
        lab.upload(f, "pipeline/")
    st, r = api(f"/api/2.0/pipelines/{pid}/updates", {"full_refresh": False})
    uid = r.get("update_id")
    print(f"\n=== {label}: start update {st} {c.mask(json.dumps(r))[:200] if not uid else ''}")
    state = None
    for _ in range(90):
        time.sleep(10)
        st, u = api(f"/api/2.0/pipelines/{pid}/updates/{uid}")
        state = u.get("update", {}).get("state")
        if state in ("COMPLETED", "FAILED", "CANCELED"):
            break
    print("update state:", state)
    if state != "COMPLETED":
        st, ev = api(f"/api/2.0/pipelines/{pid}/events?max_results=20&order_by=timestamp%20desc")
        for e in ev.get("events", []):
            if e.get("level") in ("ERROR", "WARN"):
                print("  event:", e.get("level"), c.mask(e.get("message", ""))[:500])
        break
    for t in ("inventory_replace", "inventory_cdc"):
        lab.table(f"SELECT store_id, product_id, quantity, snapshot_date FROM {lab.SCHEMA}.{t} ORDER BY store_id, product_id, quantity", f"{t} after step {i + 1}")
