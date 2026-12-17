-- Step 1: create the test table. Managed Delta, liquid clustering, row tracking.
-- Replace <catalog>, <schema> and <suffix>. Run on a serverless SQL warehouse.
CREATE TABLE <catalog>.<schema>.logs_<suffix> (
  event_time TIMESTAMP, request_id STRING, service STRING, level STRING, message STRING)
CLUSTER BY (event_time)
TBLPROPERTIES (delta.enableRowTracking = true);
