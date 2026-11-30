#!/usr/bin/env python3
"""Step 3.1 and 3.2: create the managed order_events table with liquid clustering, then the service principal and its grants.
Only ids are written to tests/.sp.json. Needs the same environment as probe.py."""
import zb_common as z

for s in (f"CREATE SCHEMA IF NOT EXISTS {z.CATALOG}.{z.SCHEMA}", f"DROP VIEW IF EXISTS {z.TABLE}_deduped",
          f"DROP MATERIALIZED VIEW IF EXISTS {z.TABLE}_dedup", f"DROP TABLE IF EXISTS {z.TABLE}",
          f"""CREATE TABLE {z.TABLE} (
  event_id STRING NOT NULL,
  order_id STRING,
  customer_id STRING,
  event_type STRING,
  amount DOUBLE,
  currency STRING,
  event_time TIMESTAMP
) CLUSTER BY (order_id)"""):
    state, _, err = z.sql(s)
    print(f"{state:10} {z.mask(s).splitlines()[0][:90]}" + (f"  {z.mask(err)}" if err else ""))
    if state != "SUCCEEDED":
        raise SystemExit(1)
info = z.ensure_service_principal()
# A recreated table has no grants, so grant again to a service principal that already exists
state, _, err = z.sql(f"GRANT MODIFY, SELECT ON TABLE {z.TABLE} TO `{info['app_id']}`")
print("grant on the table:", state, err or "")
print("service principal ready:", info["name"], "(ids saved in tests/.sp.json)")
