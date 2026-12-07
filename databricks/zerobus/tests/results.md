# Zerobus Ingest test results

Workspace: Databricks Free Edition on AWS (serverless). Table: `<catalog>.zerobus_demo.order_events`, managed, `CLUSTER BY (order_id)`, default storage.
SDK: `databricks-zerobus-ingest-sdk` 1.11.0 (Python 3.9). Run on 2026-11-30 (UTC) in one session.

## Probe (passed)
- Zerobus Ingest works on Free Edition with default storage.
- Endpoint form on AWS: `https://<workspace-id>.zerobus.<region>.cloud.databricks.com`. The Azure docs show `<workspace-id>.zerobus.<region>.azuredatabricks.net`.
- One record into a new two-column managed table: ack after 139 ms, row queryable 7.8 s after the ack.

## Scoped secret: refused by the SDK's sign-in
The Python SDK requested the `all-apis` scope when it signed in. A secret scoped only to `zerobus` was refused with
`access_denied`, "Scopes 'all-apis' are not assigned to the client <id>". `create_stream` in SDK 1.11.0 (the latest release)
has no scope option. All runs below use a secret without a scope restriction and the SDK's own `create_stream`.
Evidence: `probe_scoped_secret_output.txt` (`python tests/probe.py zerobus` reproduces it).

## Timings (1,000 order events, one stream)
Clean run:
| Format | Send returns | Send to ack | Ack to queryable | Payload |
|---|---|---|---|---|
| JSON | 5 ms | 0.336 s | 7.4 s | 178,450 B |
| Protobuf | 3 ms | 0.298 s | 5.8 s | 72,000 B |

Five runs each (`timings_output.txt`):
| Format | Send to ack, median (min to max) | Ack to queryable, median (min to max) |
|---|---|---|
| JSON | 0.40 s (0.33 to 0.49) | 3.0 s (1.0 to 3.6) |
| Protobuf | 0.31 s (0.19 to 0.37) | 3.4 s (2.3 to 3.4) |

Queryable times are measured by polling a serverless warehouse every 0.5 s. The clean runs were slower (7.4 s and 5.8 s) than the repeated runs; the five run ranges are the better guide.
A rerun after the sign-in change gave the same range as the first round (JSON ack median 0.50 s, queryable 2.4 s; protobuf 0.35 s and 3.3 s).

## REST
- Token request 200. One record 438 ms, batch of 10 records 401 ms, 3 records as `application/jsonl` 400 ms. All HTTP 200, body `{}`.
- 14 of 14 rows queryable 2.5 s after the last request.
- Wrong content type: HTTP 415 `{"error_code":"INVALID_PARAMETER_VALUE","message":"UNSUPPORTED_MEDIA_TYPE: This endpoint accepts application/json, application/jsonl"}`
- Bad token: HTTP 401 `{"X-Databricks-Reason-Phrase":"Malformed token"}`

## Exact errors (all `NonRetriableException: Invalid argument: ...`)
- String for a DOUBLE: `Record decoder/encoder error: invalid float literal at line 1 column 137. Error Code: 4044, Error State: 3.`
- Object for a DOUBLE: `Record decoder/encoder error: invalid type: map, expected a 64-bit floating point value at line 1 column 122. Error Code: 4044, Error State: 3.`
- ISO string for TIMESTAMP: `Record decoder/encoder error: invalid digit found in string at line 1 column 186. Error Code: 4044, Error State: 3.` (JSON timestamps must be integer epoch microseconds. See the timestamp check below.)
- Unknown column: `Record decoder/encoder error: unrecognized field name 'loyalty_tier' at line 1 column 197. Error Code: 4044, Error State: 3.`
- Wrong-case column: `... unrecognized field name 'ORDER_ID' ... Error Code: 4044, Error State: 3.`
- Missing NOT NULL column: `The record is missing a value for the required field "event_id", which must contain a value according to the schema. Error Code: 4045, Error State: 0.`
- New column on an open stream, after `ALTER TABLE ... ADD COLUMN coupon_code STRING`: `Record decoder/encoder error: unrecognized field name 'coupon_code' at line 1 column 193. Error Code: 4044, Error State: 3.` Old-shape records keep working on the open stream. A new stream accepts the new column.

## Timestamp check (`timestamp_check_output.txt`)
- Whole seconds as an integer or a float with .0 (1796020691, 1796020691.0): acknowledged, stored as 1970-01-01T00:29:56.020Z, `unix_micros` 1796020691. The value was read as microseconds.
- A float with a fraction (1796020691.008862): rejected, `Record decoder/encoder error: expected integer value at line 1 column 175. Error Code: 4044, Error State: 3.`
- Integer microseconds: stored correctly.
- An earlier note said fractional float seconds were accepted silently. That was wrong for this record shape; only whole-second values are accepted.

## At-least-once
The same 100 events sent twice: 200 rows, 100 distinct event_id. A view and a materialized view, both `SELECT * ... QUALIFY ROW_NUMBER() OVER (PARTITION BY event_id ORDER BY event_time DESC) = 1`, return 100 rows and 100 distinct IDs (rerun with that query).

## Usage and billing
- `system.lakeflow.zerobus_ingest` (Beta system table, after the rerun): 68 commits, 26,497 records, 3,808,331 bytes for `order_events`; 1 commit, 1 record, 44 bytes for `probe_events`.
- `system.lakeflow.zerobus_stream`: GRPC/JSON 31 streams, GRPC/PROTOBUF 7, HTTP/JSON 2, plus 40 rows with no protocol.
- `system.billing.usage` with `billing_origin_product = 'LAKEFLOW_CONNECT'` (rows arrived on 2026-11-30, the day after the runs): `usage_unit` DBU, `usage_type` PROCESSED_GB, `record_type` ORIGINAL, `product_features.lakeflow_connect.zerobus_request_type` GRPC or HTTP, `usage_metadata` = `{"table_id": ...}` only, one row per table and request type.
  `sku_name` on this workspace: `PREMIUM_JOBS_SERVERLESS_COMPUTE_US_EAST_OHIO` (a serverless jobs compute SKU, region specific, so the article does not quote it).
  Totals for the day: GRPC 0.000511 DBU over 4 tables, HTTP 0.000001 DBU over 3 tables, for about 26,700 records and 3.8 MB committed (see `usage_output.txt`). Usage is tiny for this volume.
  Screenshot: `screenshots/05-usage.png` is a rendering of the aggregated query result with table IDs left out (not a SQL editor capture).

## Differences from the docs
- Zerobus Ingest works on Free Edition.
- The SDK's sign-in requests `all-apis`, so a `zerobus` scoped secret is refused and the SDK needs a secret without a narrower scope.
- Error code 4044 is a record decode error here, not only a column-name collision.
- JSON timestamps must be epoch microseconds.
- An open stream does not accept a column added after it was opened.

## Not done
Avro, Arrow, MQTT, Kafka-compatible endpoint and OpenTelemetry were not run. The OTLP status differs between two docs pages (GA on the release-stages page, Beta in one snippet); the article does not state it. No History tab screenshot (Catalog Explorer opened Lineage instead). 

## Cleanup
- Per-run secrets were deleted when each script exited.
- `cleanup.py` deleted the service principal and `.sp.json` (HTTP 204), after the rerun too.
- Kept until you ask: table `order_events`, view `order_events_deduped`, materialized view `order_events_dedup`, table `probe_events`.
