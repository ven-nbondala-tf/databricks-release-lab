#!/usr/bin/env python3
"""Send records whose event_time is given as seconds in different forms, then read back what was stored.

    python tests/timestamp_check.py"""
import time

import events
import zb_common as z

now = time.time()
cases = [
    ("float with a fraction (seconds)", now),
    ("float with .0 (seconds)", float(int(now))),
    ("integer (seconds)", int(now)),
    ("integer (microseconds)", int(now * 1_000_000)),
]
with z.scoped_secret():
    for i, (label, value) in enumerate(cases):
        e = events.make_events(1, "tscheck")[0]
        e["event_id"], e["event_time"] = f"tscheck-{i}", value
        stream = z.new_stream()
        try:
            stream.wait_for_offset(stream.ingest_record_offset(e))
            print(f"{label:34} sent {value!r:>22}  acknowledged")
        except Exception as ex:
            print(f"{label:34} sent {value!r:>22}  {type(ex).__name__}: {z.mask(ex)}")
        finally:
            try:
                stream.close()
            except Exception:
                pass
    time.sleep(6)
state, rows, err = z.sql(f"SELECT event_id, event_time, unix_micros(event_time) FROM {z.TABLE} WHERE event_id LIKE 'tscheck-%' ORDER BY event_id")
print("stored (event_id, event_time, unix_micros):")
for r in rows or []:
    print("  ", r)
