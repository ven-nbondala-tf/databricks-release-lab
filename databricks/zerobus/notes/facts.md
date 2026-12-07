# Zerobus Ingest facts (Azure Databricks docs)

Date checked: 2026-11-29. All pages are on learn.microsoft.com (no fallback to docs.databricks.com needed). Base: https://learn.microsoft.com/en-us/azure/databricks

Short names for URLs: OV = /ingestion/zerobus-overview, ING = /ingestion/zerobus-ingest, CON = /ingestion/zerobus-concepts, FEA = /ingestion/zerobus-features, QUO = /ingestion/zerobus-quotas, PRO = /ingestion/zerobus-api-protocols, REL = /ingestion/zerobus-release-stages, SCH = /ingestion/zerobus-schema-management, ERR = /ingestion/zerobus-errors, REC = /ingestion/zerobus-recovery, BLK = /ingestion/zerobus-message-blocking, MSG = /ingestion/zerobus-message-types, NET = /ingestion/zerobus-networking, SYS = /admin/system-tables/zerobus-ingest, REG = /resources/feature-region-support#ingestion, RN = /release-notes/product/2026/november

| # | Claim | URL | Status | Checked |
|---|---|---|---|---|
| 1 | End to end: producer connects to an API, names a target Delta table, sends a message matching its schema. Service validates, makes durable, acknowledges (if interface supports acks), then materializes into the table as a separate step. "Create a table, then push data to it." | CON, OV | Confirmed | 2026-11-29 |
| 2 | An ack "confirms durability, not queryability." Confirming an offset means the record is durable, not yet queryable. | CON, BLK | Confirmed | 2026-11-29 |
| 3 | Materialization: "typically within seconds" (OV). Quota page: time to durability approx 150 ms, time to table approx 5 seconds. | OV, QUO | Confirmed | 2026-11-29 |
| 4 | At-least-once delivery when the protocol gives a durability ack and the client retries unacked records. Not exactly-once; replay can duplicate; dedupe with a stable ID (MERGE INTO or ROW_NUMBER). MQTT: use QoS 1 and retry without PUBACK; QoS 0 is best-effort. | QUO, REC | Confirmed | 2026-11-29 |
| 5 | Stream = persistent bidirectional gRPC connection to one target table; streams only in gRPC SDK API. Ordering guaranteed per stream only; no global ordering across streams. | CON | Confirmed | 2026-11-29 |
| 6 | Scaling: serverless, on by default, "scale by running more producers" and opening more streams. Over 1 trillion records into one table in under 24 hours (blog cited). | CON, OV | Confirmed | 2026-11-29 |
| 7 | Record formats over gRPC SDKs: JSON, protobuf, Apache Arrow (GA), Avro (Beta, needs admin to enable "Zerobus Ingest Avro Support" on Previews page). REST: JSON only (Content-Type application/json or application/jsonl, else HTTP 415). MQTT: UTF-8 JSON object per message. Kafka-compatible: JSON values only. OTLP: predefined schemas. Arrow not in the C# SDK. | PRO, MSG, REL, ING | Confirmed | 2026-11-29 |
| 8 | gRPC SDKs: Python, Java, Rust, Go, TypeScript GA; C++ and C# / .NET Beta. | OV, PRO, ING | Confirmed | 2026-11-29 |
| 9 | Release stages (REL, "source of truth"): gRPC SDKs GA; REST GA; OpenTelemetry (OTLP) GA; MQTT Beta; Kafka-compatible APIs Public Preview. Formats: JSON, protobuf, Arrow GA; Avro Beta. | REL | Confirmed | 2026-11-29 |
| 10 | OTLP status conflict: search snippet of /ingestion/opentelemetry/configure said Beta; REL says GA. The OTLP page itself was not fetched. | /ingestion/opentelemetry/configure | DIFFERS (unverified) | 2026-11-29 |
| 11 | Quota page calls Kafka "Public Preview" with a default 300,000 messages/second per table; PRO says Public Preview, write-only, JSON only, no consumer/admin/transactional APIs. Search snippet said Beta (older/other page). | QUO, PRO | Confirmed (Public Preview) | 2026-11-29 |
| 12 | MQTT: v5 over TLS port 8883, one connection per table, topic named after table; MQTT and Kafka do not support front-end Private Link. MQTT needs admin to turn on "Zerobus Ingest MQTT Endpoint" on Previews page (from search snippet, MQTT page not fetched). MQTT CONNECT max 16 KiB, packet max 64 KiB. | PRO, NET, QUO | Confirmed (MQTT toggle name from snippet only) | 2026-11-29 |
| 13 | Authentication: short-lived Azure Databricks OAuth token. Default = service principal client ID + secret. Also Microsoft Entra ID federation (RFC 8693 exchange): account-level or workload identity federation. SDK auto-exchange needs Python SDK 1.10.0+ or Rust SDK 2.11.0+. REST tokens expire every hour. | ING, FEA | Confirmed | 2026-11-29 |
| 14 | "Scoped secret": not a Zerobus concept in docs. OAuth token request is scoped via `authorization_details` and `resource=api://databricks/workspaces/$WORKSPACE_ID/zerobusDirectWriteApi`. | ING | NOT FOUND (scoped secret) | 2026-11-29 |
| 15 | Grants (verbatim): `GRANT USE CATALOG ON CATALOG <catalog> TO \`<UUID>\`;` `GRANT USE SCHEMA ON SCHEMA <catalog.schema> TO \`<UUID>\`;` `GRANT MODIFY, SELECT ON TABLE <catalog.schema.table_name> TO \`<UUID>\`;` Service principal also needs the "Workspace access" entitlement. | ING | Confirmed | 2026-11-29 |
| 16 | `ALL PRIVILEGES` on the table satisfies the token request (`"operations": ["zerobuswrite"]`); still needs USE CATALOG and USE SCHEMA. Keep `privileges` as `["SELECT","MODIFY"]`; any other table privilege makes the token request fail. | ING | Confirmed | 2026-11-29 |
| 17 | Table rules: target must be a managed Delta table or streaming table. Not external tables or views. Not storage behind a private endpoint. Names: ASCII letters, digits, underscores only. Column names must stay unique after underscore-to-camelCase (order_id vs orderId = error 4044). Recreating a target table not supported; do not rename/drop-recreate/replace while streams write. | CON | Confirmed | 2026-11-29 |
| 18 | Schema: "never auto-evolves"; you ALTER TABLE first, then update producers. Record must contain all non-nullable columns; nullable columns may be omitted (written as NULL); unknown column rejected unless rescue VARIANT column configured. Adding a nullable column is non-breaking. | SCH, ING | Confirmed | 2026-11-29 |
| 19 | Rescue column (VARIANT) captures extra fields; rescue column for JSON is GA. Missing required column still rejected. | SCH, REL | Confirmed | 2026-11-29 |
| 20 | Liquid clustering: recommended over partitioning; GA; keep predictive optimization enabled. Partitioned tables: no more than 100 partitions in any 5-second interval. Nesting max 42 levels of structs. Protobuf schema max 2000 columns. | QUO, SCH, FEA | Confirmed | 2026-11-29 |
| 21 | Default storage: Zerobus can write to managed tables backed by default storage. Note on ING: "This feature is generally available. For some workspaces, including workspaces with the compliance security profile enabled, a workspace admin must turn on Zerobus Ingest Default Storage from the Previews page." | ING | Confirmed | 2026-11-29 |
| 22 | Release notes exact heading: "Zerobus Ingest into default storage is now generally available", dated "November 2, 2026". Body: "Ingesting into tables backed by default storage with Zerobus Ingest in Lakeflow Connect is now generally available." | RN | Confirmed | 2026-11-29 |
| 23 | Regional availability: only select regions. Zerobus Ingest column is checked for e.g. eastus, eastus2, westus, westus2, westus3, centralus, northcentralus, southcentralus, westeurope, northeurope, uksouth, swedencentral, australiaeast, canadacentral, brazilsouth, centralindia, eastasia, southeastasia, japaneast, koreacentral, francecentral, germanywestcentral, switzerlandnorth, uaenorth, jioindiawest. NOT supported: e.g. westcentralus, canadaeast, ukwest, japanwest, southafricanorth, norwayeast. Multi-zonal everywhere except `westus` and `northcentralus` (single-az). Default storage availability is a separate column in the Serverless table. | REG, QUO | Confirmed | 2026-11-29 |
| 24 | Endpoint pattern: `<workspace-id>.zerobus.<region>.azuredatabricks.net` (SDKs use `https://` prefix; Rust example omits scheme). Example `https://1234567890123456.zerobus.eastus.azuredatabricks.net`. Workspace ID is the `o=` value in the workspace URL. Region shown in workspace switcher (e.g. `eastus`). | ING | Confirmed | 2026-11-29 |
| 25 | Quotas: throughput per stream (gRPC) 100 MB/s (1 KB messages); per target table (gRPC) 10 GB/s; records/s per stream 100,000 (1 KB); REST 10,000 requests/s; concurrent streams per workspace unlimited. All adjustable (except streams) via account rep. Kafka 300,000 messages/s per table. | QUO | Confirmed | 2026-11-29 |
| 26 | Record size: max 10 MB = 10,485,760 bytes; headers take 19 bytes. A JSON/protobuf batch is one message, so 10 MB covers the whole batch; batches commit atomically. Arrow batches are split and can be partially durable. | QUO, BLK | Confirmed | 2026-11-29 |
| 27 | Streams per table limit: not a limit (concurrent streams unlimited). | QUO | Confirmed (no limit) | 2026-11-29 |
| 28 | Buffered data retention: unflushed data held in service durable storage; deleted after 28 days with a per-stream discard event. | QUO | Confirmed | 2026-11-29 |
| 29 | Durable fallback: after a breaking table change, data goes as Parquet to `_zerobus/table_rejected_parquets/` under the table root; reload with COPY INTO. | FEA, REC | Confirmed | 2026-11-29 |
| 30 | Billing: "billed against the 'Automated Serverless' SKU." Pricing on Lakeflow Connect pricing page (databricks.com/product/pricing/lakeflow-connect). Exact `sku_name` string: not on the pages. | OV | Confirmed / sku_name NOT FOUND | 2026-11-29 |
| 31 | Billable usage filter: `billing_origin_product = 'LAKEFLOW_CONNECT'`; `product_features.lakeflow_connect.zerobus_request_type` in 'GRPC', 'HTTP', 'OTEL_GRPC', 'OTEL_HTTP', 'KAFKA', 'MQTT'. Table: system.billing.usage (via billing reference). Other usage_metadata fields: not documented on these pages. | OV | Confirmed (usage_metadata NOT FOUND) | 2026-11-29 |
| 32 | System tables (both Beta, 395-day retention, regional): `system.lakeflow.zerobus_stream` (account_id, workspace_id, stream_id, event_time, producer_id (unsupported), opened_time, closed_time, table_id, table_name, protocol GRPC/HTTP, data_format PROTOBUF/JSON, errors) and `system.lakeflow.zerobus_ingest` (..., commit_version, commit_time, committed_bytes, committed_records, tags, errors). Access: metastore admin + workspace admin, or USE and SELECT on system schemas. | SYS | Confirmed | 2026-11-29 |
| 33 | Python SDK: package `databricks-zerobus-ingest-sdk`; `pip install databricks-zerobus-ingest-sdk`; Python 3.9+. Arrow extra: `pip install "databricks-zerobus-ingest-sdk[arrow]" pyarrow`. Imports `zerobus.sdk.sync.ZerobusSdk`, `zerobus.sdk.shared.TableProperties`. | ING | Confirmed | 2026-11-29 |
| 34 | Ingest method: `ingest_record_offset()` recommended; `ingest_record()` deprecated. `wait_for_offset(offset)` and `flush()` confirm durability; `close()` flushes. Do not block per record. | BLK | Confirmed | 2026-11-29 |
| 35 | Errors, REST JSON: `{"error_code": "NOT_FOUND", "message": "Table \"catalog.schema.table\" cannot be found."}`; gRPC via `grpc-status` / `grpc-message` trailers. Python SDK raises `ZerobusException` (from zerobus.sdk.shared). | ERR, ING | Confirmed | 2026-11-29 |
| 36 | Error: schema mismatch / wrong type. Docs map to `INVALID_PARAMETER_VALUE` / `INVALID_ARGUMENT`(3) / HTTP 400 ("missing required field, an invalid schema, or an unsupported record format"). SCH says an error is returned for missing non-nullable column, unknown column, incompatible type but gives no exact message text. Column name collision: error 4044. | ERR, SCH, CON | Confirmed (code); message text NOT FOUND | 2026-11-29 |
| 37 | Error: unauthorized. `UNAUTHENTICATED` / gRPC 16 / HTTP 401 (token missing, empty, expired, invalid). `PERMISSION_DENIED` / gRPC 7 / HTTP 403 (check `MODIFY`, `SELECT`, `USE_CATALOG`, `USE_SCHEMA`). | ERR | Confirmed | 2026-11-29 |
| 38 | Error: quota exceeded. `RESOURCE_EXHAUSTED` / gRPC 8 / HTTP 429 ("rejecting requests due to resource limits"); retry with backoff and jitter. `BAD_REQUEST` / FAILED_PRECONDITION(9) when workspace quota is exhausted. Oversize: `OUT_OF_RANGE`(11) / HTTP 400. | ERR | Confirmed | 2026-11-29 |
| 39 | Error: stream closed. No dedicated code or message text for "stream closed" in the docs. After permanent failure use `get_unacked_records()`, `get_unacked_batches()`, `recreate_stream()`. Other codes: `NOT_FOUND`(5)/404, `UNAVAILABLE`(14)/503, `INTERNAL_ERROR`(13)/500, `NOT_IMPLEMENTED`(12)/501. | ERR, REC | NOT FOUND (exact stream-closed message) | 2026-11-29 |
| 40 | Networking: producers reach regional public endpoint; front-end Private Link supported for gRPC/REST (not MQTT/Kafka); to firewalled storage allowlist serverless outbound IPs; keep producers in same region. | NET | Confirmed | 2026-11-29 |
| 41 | Free Edition / serverless-only workspace support for Zerobus: not mentioned on any page. Free Edition is not an Azure workspace; check separately in the workspace. | all | NOT FOUND | 2026-11-29 |
| 42 | Pricing numbers ($/DBU): not on docs pages. | OV | NOT FOUND | 2026-11-29 |

## Status of Zerobus Ingest itself (checked 2026-11-30)
- No page gives a release stage for the service as a whole. Overview (https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-overview, updated 2026-10-01) gives none.
- November 2026 release note, dated November 2, 2026: "Zerobus Ingest into default storage is now generally available": "Ingesting into tables backed by default storage with Zerobus Ingest in Lakeflow Connect is now generally available." (https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/2026/november)
- Release stages page (https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-release-stages, 2026-11-06) lists stages per interface, format and feature, and lists default storage tables as Generally Available. It has no row for the service as a whole.

## Quickstart code

Install:

```bash
pip install databricks-zerobus-ingest-sdk
```

Table (ING, uses `unity.default.air_quality` with `humidity LONG`; OV uses `main.default.air_quality` with `humidity INT`):

```sql
CREATE TABLE unity.default.air_quality (
device_name STRING, temp INT, humidity LONG);
```

Python JSON example, verbatim from ING (values are the docs' example placeholders):

```python
import logging
from zerobus.sdk.sync import ZerobusSdk
from zerobus.sdk.shared import TableProperties

# See "Get your workspace URL and Zerobus Ingest endpoint" for information on obtaining these values.
SERVER_ENDPOINT="https://1234567890123456.zerobus.eastus.azuredatabricks.net"
DATABRICKS_WORKSPACE_URL="https://adb-1234567890123456.12.azuredatabricks.net"
TABLE_NAME="main.default.air_quality"
CLIENT_ID="your-client-id"
CLIENT_SECRET="your-client-secret"

sdk = ZerobusSdk(
    SERVER_ENDPOINT,
    DATABRICKS_WORKSPACE_URL
)

table_properties = TableProperties(TABLE_NAME)
stream = sdk.create_stream(CLIENT_ID, CLIENT_SECRET, table_properties)

try:
    for i in range(1000):
        record_dict = {
            "device_name": f"sensor-{i}",
            "temp": 20 + i % 15,
            "humidity": 50 + i % 40
        }
        stream.ingest_record_offset(record_dict)
finally:
    stream.close()
```

REST example (ING, placeholders):

```bash
curl -X POST \
  "$ZEROBUS_ENDPOINT/zerobus/v1/tables/$CATALOG.$SCHEMA.$TABLE/insert" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer $OAUTH_TOKEN" \
  -d '[{ "device_name": "device_num_1", "temp": 28, "humidity": 60 }]'
```

Token request for REST: POST `$WORKSPACE_URL/oidc/v1/token` with `grant_type=client_credentials`, `scope=all-apis`, `resource=api://databricks/workspaces/$WORKSPACE_ID/zerobusDirectWriteApi`, and `authorization_details` listing USE CATALOG, USE SCHEMA, and SELECT+MODIFY with `"operations": ["zerobuswrite"]`. Success is HTTP 200 with an empty JSON body.

## Open questions

1. Exact `sku_name` string in system.billing.usage for Zerobus (docs only say "Automated Serverless" SKU) and its `usage_metadata` fields: verify by querying usage in the workspace.
2. Does Zerobus Ingest work in the Free Edition workspace, and which cloud/region and endpoint form does it use (docs here are Azure; Free Edition is AWS-style, e.g. `.cloud.databricks.com` appears in MSG examples)? Docs.databricks.com/aws not fetched.
3. OTLP status: REL says GA, search snippet of the OTLP configure page said Beta. Fetch /ingestion/opentelemetry/configure to resolve.
4. MQTT and Kafka pages not fetched in full (MQTT Beta toggle name from snippet only; Kafka listed as Public Preview here vs Beta in a snippet).
5. No exact message text for schema mismatch or stream closed; capture by testing.
6. Rust endpoint example omits `https://`; Python uses `https://`. Confirm in testing.
7. Whether the Previews-page toggle "Zerobus Ingest Default Storage" is still needed after the Nov 2 GA (ING says "for some workspaces").
