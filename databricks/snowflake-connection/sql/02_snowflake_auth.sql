-- Snowflake side. Run only the block for the authentication type you use.

-- A) Key pair (PEM private key)
-- In your terminal (no passphrase, the JDBC driver rejects encrypted keys):
--   openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out rsa_key.p8 -nocrypt
--   openssl rsa -in rsa_key.p8 -pubout -out rsa_key.pub
-- One-line private key body for Databricks (no header, footer or line breaks):
--   grep -v "PRIVATE KEY" rsa_key.p8 | tr -d '\n'
CREATE USER IF NOT EXISTS LAB_DBX_SVC
  TYPE = SERVICE
  DEFAULT_ROLE = LAB_DBX_ROLE
  DEFAULT_WAREHOUSE = LAB_WH
  RSA_PUBLIC_KEY = '<public-key-body-without-header-and-footer>';
GRANT ROLE LAB_DBX_ROLE TO USER LAB_DBX_SVC;
-- Confirm the stored key. Compare RSA_PUBLIC_KEY_FP with:
--   openssl rsa -pubin -in rsa_key.pub -outform DER | openssl dgst -sha256 -binary | openssl enc -base64
DESC USER LAB_DBX_SVC;

-- B) Username and password (temporary, passwords for service users are being blocked)
CREATE USER IF NOT EXISTS LAB_PWD_USER
  PASSWORD = '<password>'
  MUST_CHANGE_PASSWORD = FALSE
  DEFAULT_ROLE = LAB_DBX_ROLE;
GRANT ROLE LAB_DBX_ROLE TO USER LAB_PWD_USER;

-- C) Built-in Snowflake OAuth (OAuth User to Machine) and D) OAuth access token
CREATE SECURITY INTEGRATION LAB_DBX_OAUTH
  TYPE = OAUTH
  ENABLED = TRUE
  OAUTH_CLIENT = CUSTOM
  OAUTH_CLIENT_TYPE = 'CONFIDENTIAL'
  OAUTH_REDIRECT_URI = 'https://<workspace-url>/login/oauth/snowflake.html'
  OAUTH_ISSUE_REFRESH_TOKENS = TRUE
  OAUTH_REFRESH_TOKEN_VALIDITY = 7776000
  OAUTH_ENFORCE_PKCE = TRUE;
SELECT SYSTEM$SHOW_OAUTH_CLIENT_SECRETS('LAB_DBX_OAUTH');   -- client ID and secret for Databricks
-- Lowercase user names must be double-quoted:
GRANT ROLE LAB_DBX_ROLE TO USER "<your-snowflake-user>";
-- Databricks scope: refresh_token session:role:LAB_DBX_ROLE
