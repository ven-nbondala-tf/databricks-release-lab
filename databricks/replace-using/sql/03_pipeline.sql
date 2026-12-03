-- A Lakeflow pipeline with three tables over the same snapshot files:
-- inventory_raw (every row of every file), inventory_replace (REPLACE USING) and inventory_cdc (AUTO CDC, for comparison).
-- Set the pipeline's catalog and schema to <catalog> and replace_demo, and replace <catalog> in the path below.
CREATE OR REFRESH STREAMING TABLE inventory_raw
AS SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date
FROM STREAM read_files('/Volumes/<catalog>/replace_demo/snapshots/pipeline/', format => 'csv', header => true);

CREATE OR REFRESH STREAMING TABLE inventory_replace
FLOW REPLACE USING (store_id) SEQUENCE BY snapshot_date BY NAME
SELECT store_id, product_id, quantity, snapshot_date
FROM STREAM(inventory_raw);

CREATE OR REFRESH STREAMING TABLE inventory_cdc;

CREATE FLOW inventory_cdc_flow AS AUTO CDC INTO inventory_cdc
FROM STREAM(inventory_raw)
KEYS (store_id, product_id)
SEQUENCE BY snapshot_date
STORED AS SCD TYPE 1;
