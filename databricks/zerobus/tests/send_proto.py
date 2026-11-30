#!/usr/bin/env python3
"""Step 3.5, part 2: send the same events as protobuf and measure the same timings as send_json.py.

    python tests/make_proto.py          # once, after the table schema changes
    python tests/send_proto.py [number of events] [event id prefix]"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "proto"))
import order_event_pb2  # noqa: E402
from zerobus.sdk.shared import TableProperties  # noqa: E402

import events  # noqa: E402
import zb_common as z  # noqa: E402

n = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
prefix = sys.argv[2] if len(sys.argv) > 2 else "proto"
batch = events.make_events(n, prefix)
payloads = []
for e in batch:
    m = order_event_pb2.OrderEvent()
    for k, v in e.items():
        setattr(m, k, v)
    payloads.append(m.SerializeToString())

with z.scoped_secret():
    stream = z.new_stream(properties=TableProperties(z.TABLE, order_event_pb2.OrderEvent.DESCRIPTOR))
    t0 = time.time()
    last = None
    for p in payloads:
        last = stream.ingest_record_offset(p)
    t_sent = time.time() - t0
    stream.wait_for_offset(last)
    t_acked = time.time() - t0
    stream.close()
    seconds, seen = z.wait_for_rows(f"event_id LIKE '{prefix}-%'", n)

json_bytes = sum(len(json.dumps(e)) for e in batch)
proto_bytes = sum(len(p) for p in payloads)
print(json.dumps({"format": "protobuf", "records": n, "send_seconds": round(t_sent, 3), "send_to_ack_seconds": round(t_acked, 3),
                  "ack_to_queryable_seconds": round(seconds, 1), "rows_seen": seen, "records_per_second": round(n / t_acked),
                  "payload_bytes": proto_bytes, "same_events_as_json_bytes": json_bytes}))
