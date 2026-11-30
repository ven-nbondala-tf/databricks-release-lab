#!/usr/bin/env python3
"""Step 1, the probe: is Zerobus Ingest available here? Create one small managed table, send one record with the Python SDK,
and check that the row arrives. Prints the exact error and stops if anything fails.

    export DATABRICKS_HOST=<workspace-url> DATABRICKS_TOKEN=<your token> WAREHOUSE_ID=<warehouse-id> CATALOG=<catalog>
    export ZEROBUS_WORKSPACE_ID=<workspace-id> ZEROBUS_REGION=<region>
    python tests/probe.py
"""
import sys
import time

from zerobus.sdk.shared import TableProperties
from zerobus.sdk.sync import ZerobusSdk

import zb_common as z

TABLE = f"{z.CATALOG}.{z.SCHEMA}.probe_events"
print("endpoint:", z.mask(z.ENDPOINT))
for s in (f"CREATE SCHEMA IF NOT EXISTS {z.CATALOG}.{z.SCHEMA}", f"DROP TABLE IF EXISTS {TABLE}",
          f"CREATE TABLE {TABLE} (event_id STRING, note STRING)"):
    state, _, err = z.sql(s)
    print(f"{state:10} {z.mask(s)[:90]}" + (f"  {z.mask(err)}" if err else ""))
    if state != "SUCCEEDED":
        sys.exit("probe stopped: setup failed")

scopes = tuple(x for x in sys.argv[1:] if not x.startswith("--")) or ("zerobus",)
with z.service_principal(TABLE, scopes=() if "--none" in sys.argv else scopes) as sp:
    print("secret scopes:", sp["secret_scopes"])
    import os
    try:
        sdk = ZerobusSdk(z.ENDPOINT, z.HOST)
        if "--sdk-oauth" in sys.argv:  # the SDK's own token request (asks for all-apis)
            stream = sdk.create_stream(os.environ["ZEROBUS_CLIENT_ID"], os.environ["ZEROBUS_CLIENT_SECRET"], TableProperties(TABLE))
        else:  # a token minted from the scoped secret
            stream = sdk.create_stream(table_properties=TableProperties(TABLE), headers_provider=z.ScopedHeaders(TABLE, scopes[0]))
        t0 = time.time()
        offset = stream.ingest_record_offset({"event_id": "probe-1", "note": "hello"})
        stream.wait_for_offset(offset)
        t_ack = time.time() - t0
        stream.close()
        print(f"record acknowledged after {t_ack * 1000:.0f} ms")
    except Exception as e:  # report the exact error and stop
        print("probe failed:", type(e).__name__, z.mask(e))
        sys.exit(1)
    t1 = time.time()
    for _ in range(60):
        state, rows, _ = z.sql(f"SELECT event_id, note FROM {TABLE}")
        if rows:
            print(f"row queryable {time.time() - t1:.1f} s after the acknowledgment: {rows}")
            break
        time.sleep(1)
    else:
        print("the row was not queryable within 60 s")
