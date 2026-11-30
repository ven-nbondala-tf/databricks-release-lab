Title: Zerobus Ingest in Databricks: Events to Delta, No Kafka

Subtitle: Send events from your app straight into a Delta table with Zerobus Ingest in Databricks. Learn the setup, formats, timings and when you still need Kafka.

SEO title: Zerobus Ingest in Databricks: Events to Delta, No Kafka
SEO description: Send events from your app straight into a Delta table with Zerobus Ingest in Databricks. Learn the setup, formats, timings and when you still need Kafka.
Suggested slug: zerobus-ingest-databricks-events-to-delta-no-kafka
Tags: Databricks, Data Engineering, Zerobus, Delta Lake, Streaming

---

Getting application events into a Delta table has usually meant four moving parts: the app, a message bus such as Kafka or Event Hubs, a streaming job, and the table. Zerobus Ingest in Databricks replaces that chain with one API call. Your app opens a stream to a table, sends records, and the service stores them durably and writes them to the table, generally available since November 2, 2026. This guide builds a small order events pipeline, shows the timings and exact errors, and explains when you still need a message bus. The complete code for this guide is on GitHub: https://github.com/ven-nbondala-tf/databricks-release-lab/tree/main/databricks/zerobus.

[VIDEO: add the YouTube link here]
Caption: A short walkthrough of sending order events with Zerobus Ingest.

[image: old-vs-zerobus.png | Caption: The usual chain from an app to a Delta table, and the same path with Zerobus Ingest. | Alt: Two flows side by side. Before: an app sends to Kafka or Event Hubs, then a streaming job, then a Delta table. With Zerobus: an app sends to Zerobus Ingest, then a Delta table.]

## What is Zerobus Ingest

Zerobus Ingest is a serverless service that accepts records from your application and writes them to a Unity Catalog table. You name the target table, send records that match its schema, and the service validates them, stores them durably, acknowledges them, and then materializes them in the table.

- It accepts JSON, protobuf and Apache Arrow records over gRPC SDKs for Python, Java, Rust, Go and TypeScript, and JSON over REST. These are generally available.
- OpenTelemetry is listed as generally available on the release stages page. MQTT is in Beta, and the Kafka compatible endpoint is in Public Preview.
- It runs on serverless compute, and you do not size or manage anything.
- Delivery is at least once. An acknowledgment means the record is durable, not yet queryable.
- The documentation gives about 150 ms to durability and about 5 seconds to the table.

## When to use it

Use Zerobus Ingest when one application, service or device fleet produces events and the only consumer is a Delta table. Typical cases are clickstream and order events, application logs, IoT readings and audit trails. You skip the broker, the topic, the streaming job and its checkpoints.

Choose a message bus when several systems must consume the same events, when consumers must replay old events, or when you fan out to other targets. The section "Zerobus or a message bus?" below covers this in more detail.

## Prerequisites

- A Unity Catalog workspace in a region where Zerobus Ingest is available. Default storage and Free Edition both work.
- A managed Delta table in Unity Catalog.
- A service principal with an OAuth secret, and the permissions listed in Step 2.
- Python 3.9 or above and the `databricks-zerobus-ingest-sdk` package for the SDK steps.
- A workspace ID and a region, which give you the endpoint: `https://<workspace-id>.zerobus.<region>.cloud.databricks.com` on AWS, and `<workspace-id>.zerobus.<region>.azuredatabricks.net` on Azure.

## How it works

A producer opens a stream to one table. A stream is a persistent gRPC connection, and ordering is guaranteed within a stream only. For each record the service checks the schema, writes it to durable storage, and sends back an acknowledgment with an offset. A separate step then writes the durable records to the table.

[image: sequence.png | Caption: The producer receives an acknowledgment when the record is durable. Materialization into the table follows. | Alt: A sequence diagram with four participants: producer, Zerobus stream, durable storage and Delta table. The producer opens a stream, sends records, the stream validates and stores them, and acknowledges. The stream then materializes the records into the table, and the producer closes the stream.]

Because the acknowledgment and the table write are separate, a record can be acknowledged and not yet visible in a query. Throughput scales by opening more streams and running more producers. The documented limits are 100 MB per second and 100,000 records per second per stream, 10 GB per second per table, 10 MB per record, and 10,000 requests per second for REST.

## Step-by-step guide

The steps below use an order events table. Replace the placeholders in angle brackets with your own names.

**Step 1: Create the table**

Zerobus writes to an existing managed table, so you create it first. Liquid clustering on `order_id` keeps lookups by order fast.

```sql
CREATE SCHEMA IF NOT EXISTS <catalog>.zerobus_demo;

CREATE TABLE <catalog>.zerobus_demo.order_events (
  event_id    STRING NOT NULL,
  order_id    STRING,
  customer_id STRING,
  event_type  STRING,
  amount      DOUBLE,
  currency    STRING,
  event_time  TIMESTAMP
)
CLUSTER BY (order_id);
```

[image: 01-table-details.png | Caption: The table in Catalog Explorer, a managed table clustered by order_id. | Alt: The Details tab of the order_events table in Catalog Explorer. The table type is Managed, and the clustering columns show order_id.]

**Step 2: Create a service principal with a scoped secret**

Producers should not use a personal token. A service principal needs three grants on the path to the table, plus the workspace access entitlement.

```sql
GRANT USE CATALOG ON CATALOG <catalog> TO `<service-principal-application-id>`;
GRANT USE SCHEMA ON SCHEMA <catalog>.zerobus_demo TO `<service-principal-application-id>`;
GRANT MODIFY, SELECT ON TABLE <catalog>.zerobus_demo.order_events TO `<service-principal-application-id>`;
```

Create an OAuth secret for the service principal with the `zerobus` scope and a short lifetime, and keep it in an environment variable. Do not write it into code or commit it.

```bash
export ZEROBUS_CLIENT_ID="<service-principal-application-id>"
export ZEROBUS_CLIENT_SECRET="<oauth-secret>"
```

[image: 02-grants-table.png | Caption: The table grants for the service principal. | Alt: The Permissions tab of the order_events table. The service principal has MODIFY and SELECT.]

**Step 3: Send events with the Python SDK**

The SDK keeps one stream open and returns an offset for every record, so you can send thousands of records and wait once. Install the package with `pip install databricks-zerobus-ingest-sdk`.

The SDK requests a token with the `all-apis` scope on its own. A secret limited to the `zerobus` scope is refused with `access_denied` and "Scopes 'all-apis' are not assigned to the client". To keep the secret scoped, pass a headers provider that requests a `zerobus` token for this table:

```python
import base64, json, os, urllib.parse, urllib.request
from zerobus import HeadersProvider
from zerobus.sdk.shared import TableProperties
from zerobus.sdk.sync import ZerobusSdk

HOST = os.environ["DATABRICKS_HOST"]            # https://<workspace-url>
WORKSPACE_ID = os.environ["ZEROBUS_WORKSPACE_ID"]
REGION = os.environ["ZEROBUS_REGION"]
TABLE = "<catalog>.zerobus_demo.order_events"
ENDPOINT = f"https://{WORKSPACE_ID}.zerobus.{REGION}.cloud.databricks.com"


def mint_token(table):
    cat, sch, _ = table.split(".")
    details = [
        {"type": "unity_catalog_privileges", "privileges": ["USE CATALOG"], "object_type": "CATALOG", "object_full_path": cat},
        {"type": "unity_catalog_privileges", "privileges": ["USE SCHEMA"], "object_type": "SCHEMA", "object_full_path": f"{cat}.{sch}"},
        {"type": "unity_catalog_privileges", "privileges": ["SELECT", "MODIFY"], "object_type": "TABLE", "object_full_path": table},
    ]
    form = urllib.parse.urlencode({
        "grant_type": "client_credentials",
        "scope": "zerobus",
        "resource": f"api://databricks/workspaces/{WORKSPACE_ID}/zerobusDirectWriteApi",
        "authorization_details": json.dumps(details),
    }).encode()
    basic = base64.b64encode(f"{os.environ['ZEROBUS_CLIENT_ID']}:{os.environ['ZEROBUS_CLIENT_SECRET']}".encode()).decode()
    req = urllib.request.Request(HOST + "/oidc/v1/token", data=form, headers={"Authorization": "Basic " + basic})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())["access_token"]


class ScopedHeaders(HeadersProvider):
    def __init__(self, table):
        self.table, self.token = table, None

    def get_headers(self):
        if self.token is None:
            self.token = mint_token(self.table)
        return [("authorization", f"Bearer {self.token}"),
                ("x-databricks-zerobus-table-name", self.table)]

    def invalidate(self):
        self.token = None


sdk = ZerobusSdk(ENDPOINT, HOST)
stream = sdk.create_stream(table_properties=TableProperties(TABLE),
                           options=None, headers_provider=ScopedHeaders(TABLE))
```

Now send the events. Each call returns an offset at once. `wait_for_offset` returns when everything up to that offset is durable, and `close` flushes and ends the stream.

```python
import time

last = None
for event in events:                      # a list of dicts that match the table columns
    last = stream.ingest_record_offset(event)
stream.wait_for_offset(last)              # durable
stream.close()
```

JSON timestamps must be integers in epoch microseconds, for example `int(time.time() * 1_000_000)`.

**Step 4: Query the rows**

The rows appear in the table a few seconds after the acknowledgment.

```sql
SELECT event_id, order_id, event_type, amount, event_time
FROM <catalog>.zerobus_demo.order_events
ORDER BY event_time DESC
LIMIT 20;
```

[image: 04-rows.png | Caption: Order events in the table shortly after the stream was closed. | Alt: The Sample Data tab of the order_events table showing rows with event_id, order_id, event_type, amount and event_time.]

**Step 5: Choose the record format**

JSON is the easiest to start with. Protobuf gives smaller payloads and a schema that the table defines. Generate the protobuf definition from the table instead of writing it by hand, and compile it with `protoc` or `grpcio-tools`:

```python
from zerobus.tools.generate_proto import fetch_table_info, extract_columns, generate_proto_file
```

Then create the stream with `TableProperties(TABLE, descriptor_proto)` and send serialized messages. A TIMESTAMP column maps to an int64 in the generated file. The repository's `make_proto.py` and `send_proto.py` show the full flow.

**Step 6: Send over REST**

Use REST when a device or script cannot hold a gRPC stream. You post JSON to the table's insert URL with a bearer token from the same token request as Step 3.

```bash
curl -X POST "<endpoint>/zerobus/v1/tables/<catalog>.zerobus_demo.order_events/insert" \
  -H "Authorization: Bearer $ZEROBUS_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"event_id":"rest-1","order_id":"ord-1","event_type":"order_placed","amount":19.9,"currency":"USD","event_time":1767225600000000}'
```

Use `application/jsonl` to send several records in one request, one JSON object per line.

## Example: order events from an app

This example sends the same 1,000 order events three ways and records how long each takes. The events are four per order: placed, payment captured, shipped and delivered.

| Format | Send to acknowledgment | Acknowledgment to queryable | Payload for 1,000 events |
|---|---|---|---|
| JSON over gRPC | 0.50 s (median of 5 runs) | 2.4 s | 178,450 bytes |
| Protobuf over gRPC | 0.35 s (median of 5 runs) | 3.3 s | 72,000 bytes |

The sends themselves return in a few milliseconds, because the SDK does not wait per record. The wait happens once, at the acknowledgment. The queryable times were measured by polling a serverless warehouse every half second, so they are close to the smallest value that method can show. Both formats reach the table within a few seconds. Protobuf sends about 40 percent of the bytes.

REST accepted a single record, a batch of 10 and a JSONL body with HTTP 200 in 350 to 400 ms per request, and the rows were queryable about two seconds later.

The full example, including setup and cleanup, is in the [zerobus folder](https://github.com/ven-nbondala-tf/databricks-release-lab/tree/main/databricks/zerobus) of the repository.

### Handle duplicates

Delivery is at least once, so a producer that does not see an acknowledgment and retries can write the same event twice. Sending the same 100 events twice gives 200 rows and 100 distinct event IDs. Give every event a stable ID and remove duplicates downstream with a view or a materialized view:

```sql
CREATE MATERIALIZED VIEW <catalog>.zerobus_demo.order_events_dedup AS
SELECT event_id,
       MAX(order_id)    AS order_id,
       MAX(event_type)  AS event_type,
       MAX(amount)      AS amount,
       MAX(event_time)  AS event_time
FROM <catalog>.zerobus_demo.order_events
GROUP BY event_id;
```

Both the view with `ROW_NUMBER()` and the materialized view return 100 rows and 100 distinct IDs for that test.

## Zerobus or a message bus?

Zerobus Ingest fits when your app writes to one table and no other system needs to read the same events. It removes the broker and the streaming job, and it is a good default for application events, logs and IoT data that end up in Delta.

Keep Kafka or Event Hubs when several consumers read the same stream, when you need to replay past events from an offset, or when you fan out to other systems. A Zerobus stream writes into a table, so replay and fan out then happen from the table, not from the event log. Zerobus also offers a Kafka compatible endpoint in Public Preview, so existing Kafka producers can write to a table, but it is write only and JSON only.

## Things to know

- **Schema.** Send records that match the table exactly. A string where a DOUBLE is expected fails with `Record decoder/encoder error: invalid float literal at line 1 column 137. Error Code: 4044, Error State: 3.` An object fails with `invalid type: map, expected a 64-bit floating point value`. Column names are case sensitive: `ORDER_ID` fails with `unrecognized field name 'ORDER_ID'`.
- **Timestamps.** Send integer epoch microseconds for TIMESTAMP columns in JSON. An ISO string fails with `invalid digit found in string`. A float number of seconds is accepted without an error and is read as microseconds, so the value lands in 1970.
- **Required columns.** A record without a NOT NULL column fails with `The record is missing a value for the required field "event_id", which must contain a value according to the schema. Error Code: 4045, Error State: 0.`
- **New columns.** After `ALTER TABLE ... ADD COLUMN`, an open stream keeps accepting the old record shape, but a record with the new column fails with `unrecognized field name 'coupon_code'`. Close the stream and open a new one to send the new column.
- **REST errors.** A wrong content type returns HTTP 415 with `This endpoint accepts application/json, application/jsonl`, and a bad token returns HTTP 401.
- **Errors are not retried.** Schema errors arrive as `NonRetriableException`. Fix the record instead of retrying it.
- **Billing and usage.** Usage is billed as serverless usage under `billing_origin_product = 'LAKEFLOW_CONNECT'`, with the request type in `product_features.lakeflow_connect.zerobus_request_type`. The system tables `system.lakeflow.zerobus_stream` and `system.lakeflow.zerobus_ingest` (Beta) list streams and committed records per table.

## Best practices

- Put a stable event ID in every record and remove duplicates downstream.
- Use a service principal with a scoped, short-lived secret kept in an environment variable, and delete the secret when you are done.
- Send in batches and wait for the acknowledgment once, instead of after every record.
- Use protobuf when payload size matters, and JSON when you want the quickest start.
- Keep producers in the same region as the workspace.

## Summary

Zerobus Ingest lets an application write events straight into a Unity Catalog table, with a durable acknowledgment and no broker or streaming job. The main point to remember is that an acknowledgment means the record is stored, and the table follows a few seconds later. Use it when one producer feeds one table, and keep a message bus when many consumers or replay are involved.

How do you move events into Delta today, and which part of that chain would you remove first?

## References

- [Zerobus Ingest overview](https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-overview)
- [Zerobus Ingest concepts](https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-concepts)
- [Zerobus Ingest quotas](https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-quotas)
- [Zerobus Ingest API protocols](https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-api-protocols)
- [Zerobus Ingest release stages](https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-release-stages)
- [Zerobus Ingest schema management](https://learn.microsoft.com/en-us/azure/databricks/ingestion/zerobus-schema-management)
- [Zerobus Ingest system tables](https://learn.microsoft.com/en-us/azure/databricks/admin/system-tables/zerobus-ingest)
- [November 2026 release notes](https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/2026/november)
