#!/usr/bin/env python3
"""Step 3.7: schema rules. Add a nullable column while a stream is open and keep sending, then send records the table cannot take
and print the exact error each one gets.

    python tests/schema_rules.py"""
import re
import time

import events
import zb_common as z


def one(label, record, stream=None):
    """Send one record (on a new stream unless one is given), wait for the acknowledgment and print what happened."""
    s = stream or z.new_stream()
    try:
        off = s.ingest_record_offset(record)
        s.wait_for_offset(off)
        print(f"{label:46} accepted")
        ok = True
    except Exception as e:
        print(f"{label:46} {type(e).__name__}: {z.mask(e)}")
        ok = False
    if stream is None:
        try:
            s.close()
        except Exception:
            pass
    return ok


with z.scoped_secret():
    base = events.make_events(40, "schema")

    print("== A nullable column is added while a stream is open ==")
    stream = z.new_stream()
    for e in base[:5]:
        stream.ingest_record_offset(e)
    stream.flush()
    print("5 records on the open stream: acknowledged")
    state, _, err = z.sql(f"ALTER TABLE {z.TABLE} ADD COLUMN coupon_code STRING")
    print("ALTER TABLE ADD COLUMN coupon_code STRING:", state, err or "")
    time.sleep(2)
    try:
        for e in base[5:10]:
            stream.ingest_record_offset(e)  # records in the old shape, without coupon_code
        stream.flush()
        print("5 records in the old shape on the same open stream after the ALTER: acknowledged")
    except Exception as e:
        print(f"old-shape records on the same open stream after the ALTER: {type(e).__name__}: {z.mask(e)}")
    one("coupon_code on the same open stream", {**base[10], "coupon_code": "WELCOME10"}, stream=stream)
    try:
        stream.close()
    except Exception:
        pass
    one("coupon_code on a new stream", {**base[11], "coupon_code": "SPRING5"})
    one("record without coupon_code (nullable)", base[12])

    print("== Records the table cannot take ==")
    one("amount as a string", {**base[13], "amount": "ten dollars"})
    one("amount as an object", {**base[14], "amount": {"value": 10}})
    one("event_time as an ISO string", {**base[15], "event_time": "2026-11-30T05:00:00Z"})
    one("missing event_id (NOT NULL)", {k: v for k, v in base[16].items() if k != "event_id"})
    one("unknown column", {**base[17], "loyalty_tier": "gold"})
    one("column name with different case", {**base[18], "ORDER_ID": "dup"})

    seconds, seen = z.wait_for_rows("event_id LIKE 'schema-%'", 12, timeout=60)
    print(f"rows with the schema- prefix in the table: {seen} (5 + 5 in the old shape, plus 2 accepted with the new column)")
    print(z.sql(f"SELECT event_id, coupon_code FROM {z.TABLE} WHERE event_id LIKE 'schema-%' ORDER BY event_id")[1])
