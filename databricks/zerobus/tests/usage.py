#!/usr/bin/env python3
"""Step 3.9: where Zerobus usage shows up. Summarizes the two Zerobus system tables (Beta) and the billing rows.

    python tests/usage.py

system.billing.usage rows can take hours to arrive. The Zerobus system tables fill within minutes."""
import zb_common as z

QUERIES = {
    "system.lakeflow.zerobus_stream: streams by protocol and format (this workspace)":
        "SELECT protocol, data_format, COUNT(DISTINCT stream_id) AS streams FROM system.lakeflow.zerobus_stream GROUP BY ALL ORDER BY streams DESC",
    "system.lakeflow.zerobus_ingest: committed records by table":
        "SELECT table_name, COUNT(*) AS commits, SUM(committed_records) AS records, SUM(committed_bytes) AS bytes FROM system.lakeflow.zerobus_ingest GROUP BY ALL ORDER BY records DESC",
    "system.billing.usage: Lakeflow Connect usage (billing_origin_product = 'LAKEFLOW_CONNECT'), last 7 days":
        """SELECT usage_date, sku_name, product_features.lakeflow_connect.zerobus_request_type AS request_type, usage_unit, ROUND(SUM(usage_quantity), 4) AS quantity
FROM system.billing.usage WHERE billing_origin_product = 'LAKEFLOW_CONNECT' AND usage_date >= DATE_SUB(CURRENT_DATE(), 7) GROUP BY ALL ORDER BY usage_date DESC""",
}
for title, q in QUERIES.items():
    state, rows, err = z.sql(q)
    print(f"== {title}: {state}", z.mask(err or ""))
    for r in rows or []:
        print("  ", r)
    if not rows:
        print("   (no rows yet)")
