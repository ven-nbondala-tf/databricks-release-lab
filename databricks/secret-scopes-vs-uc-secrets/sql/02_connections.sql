-- Two Snowflake connections, one for each secret store.

-- Copies the value from the scope when it is created.
CREATE CONNECTION <scope_connection> TYPE snowflake OPTIONS (
  host '<account>.snowflakecomputing.com',
  port '443',
  sfWarehouse '<warehouse>',
  sfRole '<role>',
  user '<snowflake_user>',
  pem_private_key secret('<scope>', '<key>')
);

-- Stores a reference and reads the secret at runtime.
CREATE CONNECTION <uc_connection> TYPE snowflake OPTIONS (
  host '<account>.snowflakecomputing.com',
  port '443',
  sfWarehouse '<warehouse>',
  sfRole '<role>',
  user '<snowflake_user>',
  pem_private_key '{{secrets/<catalog>.<schema>.<secret>}}'
);

CREATE FOREIGN CATALOG <scope_catalog> USING CONNECTION <scope_connection> OPTIONS (database '<database>');
CREATE FOREIGN CATALOG <uc_catalog> USING CONNECTION <uc_connection> OPTIONS (database '<database>');

-- Query each catalog.
SELECT COUNT(*) FROM <scope_catalog>.<schema>.<table>;
SELECT COUNT(*) FROM <uc_catalog>.<schema>.<table>;
