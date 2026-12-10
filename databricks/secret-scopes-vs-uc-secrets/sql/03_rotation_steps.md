# Rotate the key and compare the connections

Generate the new key pair locally. Do not paste private key material into a file in this repository.

1. Set the first key and query both catalogs. Both return rows.
2. In Snowflake, put the next public key in the second slot:
   ```sql
   ALTER USER <snowflake_user> SET RSA_PUBLIC_KEY_2 = '<new public key body>';
   ```
3. Put the new private key into the scope secret and into the Unity Catalog secret (same commands as step 1 in `01_secrets_and_grants.md`).
4. Remove the old key:
   ```sql
   ALTER USER <snowflake_user> UNSET RSA_PUBLIC_KEY;
   ```
5. Query both catalogs again.

Expected result: the Unity Catalog connection returns rows. The scope-based connection fails with `JWT token is invalid`. Recreate it, or switch it to a Unity Catalog reference.

Common errors when you write the reference:
- Reference without quotes: `PARSE_SYNTAX_ERROR`. Wrap it in single quotes.
- Scope path `{{secrets/<scope>/<key>}}`: `Invalid UC secret reference`. Use `<catalog>.<schema>.<secret>`.
- Missing secret: `The following secrets do not exist`.
