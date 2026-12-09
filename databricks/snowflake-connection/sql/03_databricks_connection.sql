-- Databricks side. The UI wizard creates the same objects.
-- Keep credentials in a secret scope, not in the statement. Create the secrets with the CLI first:
--   databricks secrets create-scope <scope>
--   databricks secrets put-secret <scope> <user-key> --string-value "LAB_DBX_SVC"
--   grep -v 'PRIVATE KEY' rsa_key.p8 | tr -d '\n' | databricks secrets put-secret <scope> <private-key-key>
-- Password, PEM, access token and M2M connections can be created in SQL.
-- U2M needs a browser sign-in, so create it in Catalog Explorer.
CREATE CONNECTION lab_snowflake TYPE snowflake
OPTIONS (
  host '<account>.snowflakecomputing.com',
  port '443',
  sfWarehouse 'LAB_WH',
  sfRole 'LAB_DBX_ROLE',
  user secret ('<scope>', '<user-key>'),
  pem_private_key secret ('<scope>', '<private-key-key>')
);

CREATE FOREIGN CATALOG lab_snowflake_catalog USING CONNECTION lab_snowflake
OPTIONS (database 'LAB_DB');

-- Check grants with a query that needs a warehouse. COUNT(*) alone can pass without one.
SELECT status, COUNT(*) AS orders, ROUND(SUM(amount), 2) AS total
FROM lab_snowflake_catalog.sales.orders
WHERE customer_id % 7 = 0
GROUP BY status;

-- Confirm pushdown: the plan should show one Snowflake node.
EXPLAIN FORMATTED
SELECT customer_id, SUM(amount) AS total
FROM lab_snowflake_catalog.sales.orders
WHERE status = 'PAID' AND updated_at >= TIMESTAMP '2026-01-01'
GROUP BY customer_id ORDER BY total DESC LIMIT 10;

-- Share the catalog with a group.
GRANT USE CATALOG ON CATALOG lab_snowflake_catalog TO `<group>`;
GRANT USE SCHEMA ON CATALOG lab_snowflake_catalog TO `<group>`;
GRANT SELECT ON CATALOG lab_snowflake_catalog TO `<group>`;
