#!/usr/bin/env python3
"""Step 3.6: send records over the REST interface, as a small device or script that cannot hold a gRPC stream would.

    python tests/send_rest.py

Mints a write token from the scoped secret (valid for one hour), then POSTs JSON to /zerobus/v1/tables/<table>/insert."""
import json
import time
import urllib.error
import urllib.request

import events
import zb_common as z

URL = f"{z.ENDPOINT}/zerobus/v1/tables/{z.TABLE}/insert"


def post(token, records, content_type="application/json", raw=None):
    body = raw if raw is not None else json.dumps(records).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={"Authorization": f"Bearer {token}", "Content-Type": content_type})
    t0 = time.time()
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read().decode()[:200], time.time() - t0
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:300], time.time() - t0


with z.scoped_secret():
    st, token = z.mint_token(z.TABLE)
    print("token request:", st)
    evs = events.make_events(14, "rest")
    runs = [("one record", [evs[0]], "application/json"), ("batch of 10 records", evs[1:11], "application/json")]
    for label, recs, ct in runs:
        code, body, secs = post(token, recs, ct)
        print(f"{label:22} HTTP {code}  {secs * 1000:.0f} ms  {z.mask(body)!r}")
    # JSON Lines: one object per line
    lines = "\n".join(json.dumps(e) for e in evs[11:14]).encode()
    code, body, secs = post(token, None, "application/jsonl", raw=lines)
    print(f"{'3 records, jsonl':22} HTTP {code}  {secs * 1000:.0f} ms  {z.mask(body)!r}")
    # A wrong content type, to see the error
    code, body, secs = post(token, None, "text/plain", raw=b"hello")
    print(f"{'wrong content type':22} HTTP {code}  {z.mask(body)!r}")
    # A bad token
    code, body, secs = post("not-a-token", [evs[0]])
    print(f"{'bad token':22} HTTP {code}  {z.mask(body)!r}")
    seconds, seen = z.wait_for_rows("event_id LIKE 'rest-%'", 14, timeout=60)
    print(f"rows queryable: {seen} of 14, {seconds:.1f} s after the last request")
