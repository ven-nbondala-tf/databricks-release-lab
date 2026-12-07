-- The same behaviour with a hand-written MERGE, run once per snapshot file.
-- <store_list> is the store in the new snapshot, for example 'S1'. <snapshot_date> is the snapshot's date. <snapshot_file> is the file to load.
-- Without the snapshot_date guard on the DELETE, a late snapshot (filtered out of the source) would delete every row of its store.
MERGE INTO <catalog>.replace_demo.inventory_merge AS t
USING (
  SELECT s.store_id, s.product_id, s.quantity, s.snapshot_date
  FROM (
    SELECT store_id, product_id, CAST(quantity AS INT) AS quantity, CAST(snapshot_date AS DATE) AS snapshot_date
    FROM read_files('<snapshot_file>', format => 'csv', header => true)
  ) s
  LEFT JOIN (SELECT store_id, MAX(snapshot_date) AS newest FROM <catalog>.replace_demo.inventory_merge GROUP BY store_id) m
    ON s.store_id = m.store_id
  WHERE m.newest IS NULL OR s.snapshot_date > m.newest
) AS s
ON t.store_id = s.store_id AND t.product_id = s.product_id
WHEN MATCHED THEN UPDATE SET *
WHEN NOT MATCHED THEN INSERT *
WHEN NOT MATCHED BY SOURCE AND t.store_id IN (<store_list>) AND t.snapshot_date < DATE'<snapshot_date>' THEN DELETE;
