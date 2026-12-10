DROP CATALOG IF EXISTS <scope_catalog>;
DROP CATALOG IF EXISTS <uc_catalog>;
DROP CONNECTION IF EXISTS <scope_connection>;
DROP CONNECTION IF EXISTS <uc_connection>;
DROP SCHEMA IF EXISTS <catalog>.<schema> CASCADE;
-- The CASCADE removes the Unity Catalog secrets in the schema.
-- In a terminal:
--   databricks secrets delete-scope <scope>
--   (delete the service principal and the local key files you created)
-- In Snowflake: drop the test user, role and warehouse you created.
