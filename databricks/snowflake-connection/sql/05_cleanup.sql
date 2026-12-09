-- Databricks side. Delete the pipeline first (Jobs & Pipelines, or: databricks pipelines delete <pipeline-id>).
DROP TABLE IF EXISTS <destination-catalog>.<destination-schema>.orders;
DROP CATALOG IF EXISTS lab_snowflake_catalog;
DROP CONNECTION IF EXISTS lab_snowflake;
-- Also drop any other connections and catalogs you created, and the secret scope:
--   databricks secrets delete-scope <scope>

-- Snowflake side. Skip DROP DATABASE if you used your own data.
-- Also drop the Entra ID and Okta security integrations and their users if you created them.
USE ROLE ACCOUNTADMIN;
DROP USER IF EXISTS LAB_DBX_SVC;
DROP USER IF EXISTS LAB_PWD_USER;
DROP SECURITY INTEGRATION IF EXISTS LAB_DBX_OAUTH;
DROP DATABASE IF EXISTS LAB_DB;
DROP WAREHOUSE IF EXISTS LAB_WH;
DROP ROLE IF EXISTS LAB_DBX_ROLE;
