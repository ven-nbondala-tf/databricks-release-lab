-- A standalone streaming table with a REPLACE USING flow, in SQL.
-- Each source file is a full snapshot for one store on one day. The flow is keyed by store_id and sequenced by snapshot_date.
CREATE OR REFRESH STREAMING TABLE <catalog>.replace_demo.inventory
FLOW REPLACE USING (store_id) SEQUENCE BY snapshot_date BY NAME
SELECT store_id,
       product_id,
       CAST(quantity AS INT) AS quantity,
       CAST(snapshot_date AS DATE) AS snapshot_date
FROM STREAM read_files('/Volumes/<catalog>/replace_demo/snapshots/replace/', format => 'csv', header => true);
