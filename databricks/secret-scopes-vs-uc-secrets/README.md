# Databricks secret scopes vs Unity Catalog secrets

Medium article: https://medium.com/@nagarajubru/databricks-secret-scopes-vs-unity-catalog-secrets-023009ef420f

Companion code for the article "Databricks Secret Scopes vs Unity Catalog Secrets".

## What it does
Creates a secret in a secret scope and a secret in Unity Catalog, grants access to each, builds two Snowflake connections (one copies the scope value, one references the Unity Catalog secret), rotates the key and shows how each connection behaves. It also includes an audit query.

## Prerequisites
- A Databricks workspace with Unity Catalog.
- `dbutils.secrets.get(catalog, schema, key)` needs serverless environment version 4 or later, or Databricks Runtime 17.3 LTS or later.
- `USE CATALOG`, plus `CREATE SECRET` (granted on the catalog), to create a Unity Catalog secret.
- Databricks CLI configured for the workspace.
- A Snowflake user with key pair authentication.

## Setup and run
1. `sql/01_secrets_and_grants.md`: create the secrets and grant access.
2. `sql/02_connections.sql`: create both connections and foreign catalogs, then query each.
3. `sql/03_rotation_steps.md`: rotate the key and query both again.
4. `sql/04_audit.sql`: check the audit events.

Copy `.env.example` to `.env` for your own values. Keep `.env` out of git.

## Expected result
Before the rotation both connections return rows. After the old key is removed, the Unity Catalog connection returns rows and the scope-based connection fails with `JWT token is invalid`.

## Cleanup
Run `sql/05_cleanup.sql` and the terminal commands in its comments.
