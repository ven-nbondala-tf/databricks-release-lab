# Step 1 to 3: create the secrets and grant access

Run in a terminal with the Databricks CLI configured. Values come from standard input or the UI. Do not put a real value in a file in this repository.

```bash
# Secret scope and one scope secret
databricks secrets create-scope <scope>
cat <key-file> | databricks secrets put-secret <scope> <key>

# Scope ACL (applies to every secret in the scope)
databricks secrets put-acl <scope> <principal> READ

# Unity Catalog secret: create it in Catalog Explorer
# (schema, Create, Secret), or use the REST API:
databricks api post /api/2.1/unity-catalog/secrets \
  --json '{"catalog_name":"<catalog>","schema_name":"<schema>","name":"<secret>","value":"<value>"}'

# Per-secret privilege
databricks api patch /api/2.1/unity-catalog/permissions/secret/<catalog>.<schema>.<secret> \
  --json '{"changes":[{"principal":"<principal>","add":["READ_SECRET"]}]}'
```

```sql
GRANT USE CATALOG ON CATALOG <catalog> TO `<principal>`;
GRANT USE SCHEMA ON SCHEMA <catalog>.<schema> TO `<principal>`;
```
