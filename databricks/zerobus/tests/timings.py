#!/usr/bin/env python3
"""Run send_json.py and send_proto.py several times and print the median and range of each timing.

    python tests/timings.py [runs]"""
import json
import statistics
import subprocess
import sys
import os

runs = int(sys.argv[1]) if len(sys.argv) > 1 else 5
here = os.path.dirname(os.path.abspath(__file__))
out = {}
for fmt, script in (("json", "send_json.py"), ("protobuf", "send_proto.py")):
    rows = []
    for i in range(1, runs + 1):
        prefix = f"t{fmt[:4]}{i}"
        r = subprocess.run([sys.executable, os.path.join(here, script), "1000", prefix], capture_output=True, text=True)
        line = [l for l in r.stdout.splitlines() if l.startswith("{")][-1]
        rows.append(json.loads(line))
    out[fmt] = rows
    for key in ("send_to_ack_seconds", "ack_to_queryable_seconds"):
        v = [r[key] for r in rows]
        print(f"{fmt:9} {key:26} median {statistics.median(v):.2f}  min {min(v):.2f}  max {max(v):.2f}  (n={len(v)})")
    print(f"{fmt:9} payload bytes for 1000 events: {rows[0].get('payload_bytes', rows[0].get('same_events_as_json_bytes', ''))}")
