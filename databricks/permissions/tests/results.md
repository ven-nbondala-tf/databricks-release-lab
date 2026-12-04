# Permission test results

Run on 2026-12-03 (UTC). Test identities were service principals that ran each statement as themselves on a serverless SQL warehouse, or called the REST APIs with their own token. The scripts are `run_walkthrough.py` and `run_more.py`; output is in `walkthrough_output.txt` and `more_output.txt`. Earlier runs are kept as `walkthrough_first_run_old_token_output.txt` and `more_first_run_output.txt`.

## Test 1: one request through every layer
The same query (`SELECT region, SUM(amount) ... FROM <catalog>.perm_demo.sales GROUP BY region`) ran after each change.
| Step | State | Result |
|---|---|---|
| 1a. Workspace access only, no SQL entitlement | refused | HTTP 403 `This API is disabled for users without the databricks-sql-access or workspace-consume entitlements. Contact your administrator for more information.` |
| 1a2. Entitlement `databricks-sql-access` added, still the old token | refused | The same HTTP 403. The change reached a new token only. |
| 1b. New token, no USE CATALOG (the warehouse was not the blocker, see below) | failed | `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal '<name>' does not have USE CATALOG on Catalog '<catalog>'. SQLSTATE: 42501` |
| 1c. CAN_USE on the warehouse granted explicitly | failed | the same USE CATALOG error |
| 1d. USE CATALOG granted | failed | `... does not have USE SCHEMA on Schema '<catalog>.perm_demo'. SQLSTATE: 42501` |
| 1e. USE SCHEMA granted | failed | `... does not have SELECT on Table '<catalog>.perm_demo.sales'. SQLSTATE: 42501` |
| 1f. SELECT granted | succeeded | 4 rows |

- Finding: an entitlement added after a token was issued does not apply to that token. The old token kept getting the 403; a token issued after the change worked. (A service principal created with the entitlement worked on its first token.)
- Not tested: the missing CAN USE on the warehouse. The warehouse's access control list gives the `users` group CAN_USE and `admins` CAN_MANAGE by default, so every test identity already had CAN_USE. Changing the list would change the shared warehouse. The error is described from the docs.

## Test 2: inheritance
`GRANT SELECT ON SCHEMA` made the existing table readable, and a table created after the grant (`created_later`) was readable without a new grant (1 row returned). The earlier table-level SELECT had been revoked first.

## Test 3: BROWSE
- With BROWSE on the catalog only, a SQL query for names in `information_schema.tables` failed: `Principal ... does not have USE CATALOG on Catalog '<catalog>'`. Data queries fail the same way.
- Through the Unity Catalog REST API, `GET /api/2.1/unity-catalog/tables?catalog_name=...&schema_name=...` failed with HTTP 403 `PERMISSION_DENIED ... does not have USE CATALOG`. The same call with `include_browse=true` succeeded and returned the four table names, and a single table showed its 3 columns with `browse_only: true`.
- With BROWSE, USE CATALOG and USE SCHEMA but no SELECT: `[INSUFFICIENT_PERMISSIONS] ... does not have SELECT on Table '<catalog>.perm_demo.sales'`.

## Test 4: ownership
- Ownership of a table was transferred to the service principal with `ALTER TABLE ... OWNER TO`. With no USE CATALOG or USE SCHEMA, the owner could not read it: `does not have USE CATALOG on Catalog`. The docs disagree on whether owners need usage privileges; here they do.
- With USE CATALOG and USE SCHEMA only, the owner could SELECT and INSERT with no other grant, and could not read a table it does not own (`does not have SELECT`).
- `SHOW GRANTS ON TABLE` for the owned table listed nothing: the owner has no explicit grant.
- A group as owner could not be tested. `GRANT` and `ALTER ... OWNER TO` with a group created through the workspace SCIM API failed: `[ErrorClass=PRINCIPAL_DOES_NOT_EXIST.PRINCIPAL_DOES_NOT_EXIST] Could not find principal with name perm-test-group.` Unity Catalog does not see workspace-local groups, and an account group could not be created from here (an account-level action). Described from the docs.

## Test 5: a job whose run-as identity lacks SELECT
A service principal created a serverless notebook job that reads the table, so it is the job's run-as identity. It had USE CATALOG and USE SCHEMA only. The person starting the job (the owner of the table) could read the table.
- 5a, run-as without SELECT: the run failed, `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal '<service principal>' does not have SELECT on Table '<catalog>.perm_demo.sales'. SQLSTATE: 42501`.
- 5b, after SELECT was granted to the run-as identity: the run succeeded.
- Setting `run_as` to another service principal from the API failed: `Cannot bind the service principal provided in 'run_as' field (...) to the job. The user creating or updating the job must have 'servicePrincipal.user' role on the service principal.` The service principal role could not be granted through the workspace permissions API (the object type is not supported there), so the job was created by the service principal itself.

## Test 6: CAN VIEW on a job
A service principal with CAN_VIEW on the job: `POST /api/2.2/jobs/run-now` returned HTTP 403 `User <id> does not have Manage Run or Owner or Admin permissions on job <id>`. It could read the job settings (`GET /api/2.2/jobs/get`, HTTP 200).

## Test 7: workspace admin without SELECT
A service principal added to the `admins` group:
- with no Unity Catalog privileges: `does not have USE CATALOG on Catalog '<catalog>'`;
- with USE CATALOG and USE SCHEMA: `does not have SELECT on Table '<catalog>.perm_demo.sales'`;
- `GRANT SELECT ON TABLE ... TO <itself>`: `PERMISSION_DENIED: Principal '<name>' does not have MANAGE on Table '<catalog>.perm_demo.sales'.`
Being a workspace admin gave no data access and no right to grant it on an object it does not own.

## Test 8: dashboard credentials
Not tested. A viewer without table access needs a second user who opens a published dashboard, and the dashboard APIs do not render a dashboard as a viewer. Described from the docs: "Share data permissions" (default) and "Individual data permissions".

## Test 9: row filter and column mask
A row filter (`region = 'North'`) and a column mask (amount shown only when `current_user()` looks like an email) were set on a copy of the table with `ALTER TABLE ... SET ROW FILTER` and `ALTER COLUMN ... SET MASK`. A service principal with SELECT only saw 2 rows (both North) with `amount` NULL. The owner (the person who created them) saw the same 2 rows with the amounts visible (900.00 and 500.00): the row filter applies to the owner too, and only the mask function decides who sees values.

## Cleanup (recorded)
Every test grant was revoked, the test group, the job, the test notebook and all test service principals were deleted (HTTP 204). Checked afterwards (`cleanup_check_output.txt`): 0 test service principals, 0 test groups, 0 test jobs, no service principal in `admins`, no grants on the demo schema or tables, and the catalog's grants as before (BROWSE for account users, USE CATALOG for others). The demo schema `<catalog>.perm_demo` and its tables are still in the workspace until you ask.

## Differences from the docs
- Owners need USE CATALOG and USE SCHEMA (the permissions page contradicts itself).
- `include_browse=true` is needed to see BROWSE-only objects through the API, and SQL `information_schema` needs USE CATALOG.
- An entitlement change applies to new tokens only.
- Workspace-local groups cannot be used in `GRANT` or as owner.
- The service principal user role cannot be set through the workspace permissions API.
