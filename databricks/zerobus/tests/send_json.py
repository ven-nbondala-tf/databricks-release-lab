#!/usr/bin/env python3
"""Step 3.3: send 1,000 order events as JSON over one gRPC stream, wait for the acknowledgment and measure the timings.

    python tests/send_json.py [number of events] [event id prefix]

Needs the environment described in probe.py. The secret is created for this run only and deleted at the end."""
import json
import sys
import time

import events
import zb_common as z

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
prefix = sys.argv[2] if len(sys.argv) > 2 else "json"
batch = events.make_events(n, prefix)

with z.scoped_secret():
    stream = z.new_stream()
    t0 = time.time()
    last = None
    for e in batch:
        last = stream.ingest_record_offset(e)  # returns at once with an offset, no waiting per record
    t_sent = time.time() - t0
    stream.wait_for_offset(last)  # durable: every record up to this offset is stored
    t_acked = time.time() - t0
    stream.close()
    t_ack_done = time.time()
    seconds, seen = z.wait_for_rows(f"event_id LIKE '{prefix}-%'", n)

result = {"format": "json", "records": n, "send_seconds": round(t_sent, 3), "send_to_ack_seconds": round(t_acked, 3),
          "ack_to_queryable_seconds": round(seconds, 1), "rows_seen": seen,
          "records_per_second": round(n / t_acked)}
print(json.dumps(result))
