# Connect Databricks to Snowflake

Companion code for the article "How to Connect Databricks to Snowflake (Ingest or Query)".

## What it does
Creates a Snowflake role, warehouse and grants, then a Databricks connection and foreign catalog with one of four authentication types (key pair, password, built-in OAuth, access token). It also covers a query-based ingestion pipeline that copies one table into Delta.

## Prerequisites
- Databricks: `CREATE CONNECTION` on the metastore, `CREATE CATALOG`, serverless SQL warehouse or Runtime 13.3 LTS or above.
- Snowflake: a role that can create users, roles, grants and security integrations.
- A table with a primary key and a cursor column for ingestion.

## Setup and run
1. `sql/01_snowflake_setup.sql`: role, warehouse, database, schema, test table and grants.
2. `sql/02_snowflake_auth.sql`: run the block for your authentication type.
3. Create the connection and foreign catalog in the UI (Catalog, Connect, Connections), or run `sql/03_databricks_connection.sql`.
4. Create the pipeline in Data Ingestion, Snowflake. Set the cursor column and primary key.
5. `sql/04_change_rows.sql`: change rows, run the pipeline again.

## Expected result
The foreign catalog query returns the same rows as Snowflake. The pipeline writes a streaming table with the same columns. After an update and an insert in Snowflake, the next run changes one row and adds one.

## Cleanup
Delete the pipeline, then run `sql/05_cleanup.sql`.
