# Zerobus Ingest test results

Workspace: Databricks Free Edition on AWS (serverless). Table: `<catalog>.zerobus_demo.order_events`, managed, `CLUSTER BY (order_id)`, default storage.
SDK: `databricks-zerobus-ingest-sdk` 1.11.0 (Python 3.9). Run on 2026-11-30 (UTC) in one session.

## Probe (passed)
- Zerobus Ingest works on Free Edition with default storage.
- Endpoint form on AWS: `https://<workspace-id>.zerobus.<region>.cloud.databricks.com`. The Azure docs show `<workspace-id>.zerobus.<region>.azuredatabricks.net`.
- One record into a new two-column managed table: ack after 139 ms, row queryable 7.8 s after the ack.

## Scoped secret: the SDK's own OAuth request is refused
A service principal secret created with scope `zerobus` is refused by the SDK's built-in token request:
`access_denied`, "Scopes 'all-apis' are not assigned to the client <id>".
The SDK asks for `all-apis`. Workaround used for every run: a custom `HeadersProvider` (see `zb_common.py`) that
POSTs to `/oidc/v1/token` with `scope=zerobus`, `resource=api://databricks/workspaces/<workspace-id>/zerobusDirectWriteApi`
and `authorization_details` (USE CATALOG, USE SCHEMA, SELECT and MODIFY), then sends the gRPC headers
`authorization: Bearer <token>` and `x-databricks-zerobus-table-name: <table>`. The header names are not in the docs; they were read from the SDK binary.
Evidence: `probe_scoped_secret_output.txt`.

## Timings (1,000 order events, one stream)
| Format | Send returns | Send to ack | Ack to queryable | Payload |
|---|---|---|---|---|
| JSON (clean run) | 6 ms | 0.345 s | 6.1 s | 178,450 B |
| Protobuf (clean run) | 1 ms | 0.408 s | 2.3 s | 72,000 B |

Five runs each (`timings_output.txt`):
| Format | Send to ack, median (min to max) | Ack to queryable, median (min to max) |
|---|---|---|
| JSON | 0.50 s (0.35 to 0.64) | 2.40 s (2.20 to 3.40) |
| Protobuf | 0.35 s (0.19 to 0.56) | 3.30 s (2.20 to 3.50) |

Queryable times are measured by polling a serverless warehouse every 0.5 s, so 2.2 s is close to the floor of this method.
The first clean run (6.1 s) was the slowest; the repeated runs are the better guide. JSON and protobuf are not different in a meaningful way on latency here; protobuf payload is about 40 percent of the JSON size.

## REST
- Token request 200. One record 351 ms, batch of 10 records 400 ms, 3 records as `application/jsonl` 400 ms. All HTTP 200, body `{}`.
- 14 of 14 rows queryable 2.2 s after the last request.
- Wrong content type: HTTP 415 `{"error_code":"INVALID_PARAMETER_VALUE","message":"UNSUPPORTED_MEDIA_TYPE: This endpoint accepts application/json, application/jsonl"}`
- Bad token: HTTP 401 `{"X-Databricks-Reason-Phrase":"Malformed token"}`

## Exact errors (all `NonRetriableException: Invalid argument: ...`)
- String for a DOUBLE: `Record decoder/encoder error: invalid float literal at line 1 column 137. Error Code: 4044, Error State: 3.`
- Object for a DOUBLE: `Record decoder/encoder error: invalid type: map, expected a 64-bit floating point value at line 1 column 122. Error Code: 4044, Error State: 3.`
- ISO string for TIMESTAMP: `Record decoder/encoder error: invalid digit found in string at line 1 column 186. Error Code: 4044, Error State: 3.` (JSON timestamps must be integer epoch microseconds. Float seconds are accepted silently and land in 1970.)
- Unknown column: `Record decoder/encoder error: unrecognized field name 'loyalty_tier' at line 1 column 197. Error Code: 4044, Error State: 3.`
- Wrong-case column: `... unrecognized field name 'ORDER_ID' ... Error Code: 4044, Error State: 3.`
- Missing NOT NULL column: `The record is missing a value for the required field "event_id", which must contain a value according to the schema. Error Code: 4045, Error State: 0.`
- New column on an open stream, after `ALTER TABLE ... ADD COLUMN coupon_code STRING`: `Record decoder/encoder error: unrecognized field name 'coupon_code' at line 1 column 193. Error Code: 4044, Error State: 3.` Old-shape records keep working on the open stream. A new stream accepts the new column.

## At-least-once
The same 100 events sent twice: 200 rows, 100 distinct event_id. A view with `ROW_NUMBER()` and a materialized view with `GROUP BY event_id` both return 100 rows.

## Usage and billing
- `system.lakeflow.zerobus_ingest` (Beta system table): 42 commits, 14,264 records, 2,045,649 bytes for `order_events`; 1 commit, 1 record, 44 bytes for `probe_events`.
- `system.lakeflow.zerobus_stream`: GRPC/JSON 31 streams, GRPC/PROTOBUF 7, HTTP/JSON 2, plus 40 rows with no protocol.
- `system.billing.usage` with `billing_origin_product = 'LAKEFLOW_CONNECT'`: no rows at the time of writing (docs: usually within 12 hours). The real `sku_name` and `usage_metadata` could not be recorded, and there is no billing screenshot. The article describes billing from the docs only.

## Differences from the docs
- AWS endpoint form instead of the Azure one.
- Zerobus Ingest works on Free Edition.
- SDK token request uses `all-apis`, so a `zerobus`-scoped secret needs a custom headers provider.
- Error code 4044 is a record decode error here, not only a column-name collision.
- JSON timestamps must be epoch microseconds.
- An open stream does not accept a column added after it was opened.

## Not done
Avro, Arrow, MQTT, Kafka-compatible endpoint and OpenTelemetry were not run. The OTLP status differs between two docs pages (GA on the release-stages page, Beta in one snippet); the article does not state it. No History tab screenshot (Catalog Explorer opened Lineage instead). No usage billing screenshot (no rows yet).

## Cleanup
- Per-run secrets were deleted when each script exited.
- `cleanup.py` deleted the service principal and `.sp.json` (HTTP 204).
- Kept until you ask: table `order_events`, view `order_events_deduped`, materialized view `order_events_dedup`, table `probe_events`.
