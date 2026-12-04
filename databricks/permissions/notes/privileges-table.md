# Unity Catalog privileges table (Azure Databricks)

Sources, fetched with curl on 2026-12-03:
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/privileges-reference (page says last updated 2026-11-26)
- https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/permissions-concepts (page says last updated 2026-11-09)

The page header says this is Privilege Model version 1.0.

## A. Privileges by purpose

### Access

| Privilege | Granted on | What it allows | Passes down to children | Status label |
|---|---|---|---|---|
| `USE CATALOG` | catalog | Required to interact with any object inside a catalog. Does not itself grant access to data. | not stated | no label |
| `USE SCHEMA` | catalog, schema | Required to interact with any object inside a schema. Does not itself grant access to data. | yes (catalog grant applies to all current and future schemas) | no label |
| `BROWSE` | catalog, external location, other: external metadata, clean room | Discover objects, view their metadata, and request access to them without needing USE CATALOG or USE SCHEMA. Granted at the catalog level. | yes (catalog-level grant applies to all objects in the catalog, but does not appear as an inherited privilege on schemas and children) | no label |
| `READ METADATA` | metastore, catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential, connection, other: clean room, external metadata, feature, flow, secret, service, service credential | View all owner-visible metadata for an object, including permissions, row filters, column masks, and ABAC policies, without the ability to modify it or read its data. A child of MANAGE. | yes (also when granted on the metastore) | no label |
| `EXTERNAL USE SCHEMA` | catalog, schema | Obtain a temporary credential to access Unity Catalog tables from an external processing engine via open APIs or Iceberg REST APIs. | yes | no label |
| `EXTERNAL USE LOCATION` | external location | Obtain a temporary credential to access a Unity Catalog external location from an external processing engine. | not stated | no label |

### Read

| Privilege | Granted on | What it allows | Passes down to children | Status label |
|---|---|---|---|---|
| `SELECT` | catalog, schema, table, view, materialized view, other: share (grantable to a recipient) | Query data from a table, view, materialized view, or OpenSharing share. | yes | no label |
| `READ VOLUME` | catalog, schema, volume | Read files and directories stored inside a volume. | yes | no label |
| `READ FILES` | external location, storage credential | Read files directly from a cloud storage path configured as an external location. | not stated | no label |
| `EXECUTE` | catalog, schema, function, model | Invoke a function or load a registered model for inference. Also lets you view function definitions and model metadata. | yes | no label |
| `READ FEATURE` | catalog, schema, other: feature | Read a feature's metadata and materialized data, and use it for model inference and training. | yes | no label |
| `READ FLOW` | catalog, schema, other: flow | Describe a flow and read its definition and state. In Beta. | yes | Beta |
| `READ SECRET` | catalog, schema, other: secret | Retrieve a secret value from a notebook or job. | yes | no label |
| `ACCESS` | other: service credential | Use a service credential to access an external service. | not stated | no label |
| `EXECUTE CLEAN ROOM TASK` | other: clean room | Run notebooks and view details in a clean room. | not stated | no label |

### Write

| Privilege | Granted on | What it allows | Passes down to children | Status label |
|---|---|---|---|---|
| `MODIFY` | catalog, schema, table, other: external metadata | Insert, update, and delete data in a table. | yes | no label (its children INSERT, UPDATE, DELETE are Beta) |
| `INSERT` | catalog, schema, table | Add new data to a table. | yes | Beta |
| `UPDATE` | catalog, schema, table | Modify existing data in a table. | yes | Beta |
| `DELETE` | catalog, schema, table | Delete data from a table. | yes | Beta |
| `WRITE VOLUME` | catalog, schema, volume | Add, modify, or delete files inside a volume. | yes | no label |
| `WRITE FILES` | external location, storage credential | Write files directly to a cloud storage path configured as an external location. | not stated | no label |
| `REFRESH` | catalog, schema, materialized view | Manually trigger a refresh of a materialized view. | yes | no label |
| `REFRESH FLOW` | catalog, schema, other: flow | Refresh a flow. In Beta. | yes | Beta |
| `WRITE FLOW` | catalog, schema, other: flow | Reset or rewind a flow's streaming checkpoint. In Beta. | yes | Beta |
| `WRITE SECRET` | catalog, schema, other: secret | Update a secret value, without access to the current value. | yes | no label |
| `MODIFY CLEAN ROOM` | other: clean room | Update a clean room's data assets, notebooks, and comments. | not stated | no label |

### Create

| Privilege | Granted on | What it allows | Passes down to children | Status label |
|---|---|---|---|---|
| `CREATE CATALOG` | metastore | Create a catalog in the metastore. | no (metastore-level) | no label |
| `CREATE CLEAN ROOM` | metastore | Create a clean room for multi-party collaboration without sharing underlying data. | no (metastore-level) | no label |
| `CREATE CONNECTION` | metastore, other: service credential | Create a connection to an external database for Lakehouse Federation. | no (metastore-level); not stated on service credential | no label |
| `CREATE EXTERNAL LOCATION` | metastore, storage credential | Create an external location that associates a cloud storage path with a storage credential. Required on both the metastore and the storage credential. | no (metastore-level); not stated on storage credential | no label |
| `CREATE EXTERNAL METADATA` | metastore | Create external metadata objects for use in custom data lineage configurations. | no (metastore-level) | no label |
| `CREATE EXTERNAL TABLE` | external location, storage credential | Create external tables at a specific cloud storage path using an external location or storage credential. | not stated | no label |
| `CREATE EXTERNAL VOLUME` | external location | Create external volumes using an external location. | not stated | no label |
| `CREATE FEATURE` | catalog, schema | Create a feature in a schema. | yes | no label |
| `CREATE FLOW` | catalog, schema | Create a flow in a schema. Granted at the catalog or schema level. In Beta. | yes | Beta |
| `CREATE FOREIGN SECURABLE` | external location | Specify authorized cloud storage paths when creating a foreign catalog. | not stated | no label |
| `CREATE FUNCTION` | catalog, schema | Create functions in a schema. | yes | no label |
| `CREATE MANAGED STORAGE` | external location | Set a custom storage location for managed tables at the catalog or schema level, overriding the metastore default. | not stated | no label |
| `CREATE MATERIALIZED VIEW` | catalog, schema | Create materialized views in a schema. | yes | no label |
| `CREATE MODEL` | catalog, schema | Create MLflow registered models in a schema. | yes | no label |
| `CREATE MODEL VERSION` | model | Register a new version of an existing MLflow registered model. | not stated | no label |
| `CREATE SCHEMA` | catalog | Create a schema in a catalog. | not stated | no label |
| `CREATE SECRET` | catalog, schema | Create a secret in a schema. Granted at the catalog or schema level. | yes | no label |
| `CREATE SERVICE` | catalog, schema | Create a service (model service, model provider service, MCP service, or agent service) in a schema. | yes | no label |
| `CREATE SERVICE CREDENTIAL` | metastore | Create a service credential in the metastore. | no (metastore-level) | no label |
| `CREATE STORAGE CREDENTIAL` | metastore | Create a storage credential in the metastore. | no (metastore-level) | no label |
| `CREATE TABLE` | catalog, schema | Create tables or views in a schema. | yes | no label |
| `CREATE VOLUME` | catalog, schema | Create volumes in a schema. | yes | no label |

### Administer

| Privilege | Granted on | What it allows | Passes down to children | Status label |
|---|---|---|---|---|
| `MANAGE` | catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential, connection, other: clean room, external metadata, feature, flow, secret, service credential, service (service appears only in the summary table) | Manage privileges, transfer ownership, rename, and drop an object. | yes (MANAGE on a container is also MANAGE on all child objects) | no label |
| `ALL PRIVILEGES` | catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential, connection, other: feature, flow, secret, external metadata, service credential, service, clean room | Perform all capabilities on an object and its children. ALL PRIVILEGES does not include the EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, or READ METADATA privileges. | yes (page: applies to the securable object and its child objects) | no label |
| `APPLY TAG` | catalog, schema, table, view, materialized view, volume, model, other: external metadata, flow, secret, service (on functions: registered models only) | Add and edit tags on an object. For tables and views, also enables column tagging. For registered models, also enables version tagging. | not stated | Public Preview for tags on external metadata objects; otherwise no label |
| `MANAGE ACCESS CONTROL` | other: not stated (page says "on an object") | Manage privileges, ownership, and access control policies on an object. A child of MANAGE. This privilege can be denied through an ABAC DENY policy, but not granted. | not stated | no label (page mentions ABAC DENY policies are Beta) |
| Ownership (not a privilege) | every securable object | Owner has all capabilities on the object and can manage all child objects, grant and revoke privileges, transfer ownership and drop it; ALL PRIVILEGES and MANAGE are not explicitly assigned to owners | no: ownership does not inherit downward; owners can still manage child objects | no label |

### Sharing and connections

| Privilege | Granted on | What it allows | Passes down to children | Status label |
|---|---|---|---|---|
| `USE CONNECTION` | connection | List and view connection details. Required to use remote_query against an external database. | not stated | no label |
| `CREATE FOREIGN CATALOG` | connection | Create foreign catalogs using a Lakehouse Federation connection. | not stated | no label |
| `CREATE SHARE` | metastore | Create an OpenSharing share in the metastore. | no (metastore-level) | no label |
| `CREATE RECIPIENT` | metastore | Create an OpenSharing recipient object in the metastore. | no (metastore-level) | no label |
| `CREATE PROVIDER` | metastore | Create an OpenSharing provider object in the metastore. | no (metastore-level) | no label |
| `USE SHARE` | metastore | View OpenSharing shares and their assets as a provider user. | no (metastore-level) | no label |
| `SELECT` (on a share) | share (can be granted to RECIPIENT) | When applied to a share, allows a recipient to select from the share. | not stated | no label |
| `MANAGE ALLOWLIST` | metastore | Add or modify allowed paths for init scripts, JARs, and Maven coordinates on Unity Catalog-enabled clusters. | no (metastore-level) | no label |
| `USE PROVIDER` | metastore | View OpenSharing providers in the metastore and mount shared catalogs as a recipient user. | no (metastore-level) | no label |
| `USE RECIPIENT` | metastore | View OpenSharing recipients and their shares as a provider user. | no (metastore-level) | no label |
| `SET SHARE PERMISSION` | metastore | Grant an OpenSharing recipient access to a share. | no (metastore-level) | no label |
| `USE MARKETPLACE ASSETS` | metastore | Get or request access to data products shared in Databricks Marketplace. | no (metastore-level) | no label |

### Placed by me

- `READ FEATURE`, `READ FLOW`, `READ SECRET`: Read. They are read-type privileges on feature, flow, secret objects.
- `ACCESS`: Read. It lets a user use a service credential to reach an external service; no better group exists.
- `EXECUTE CLEAN ROOM TASK`: Read. It runs clean room notebooks and views details.
- `WRITE FLOW`, `REFRESH FLOW`, `WRITE SECRET`, `MODIFY CLEAN ROOM`: Write. Write-type privileges on flow, secret, clean room.
- `CREATE CLEAN ROOM`, `CREATE CONNECTION` and all other CREATE privileges except the four below: Create (you listed connection and the rest of the CREATE family).
- `CREATE FOREIGN CATALOG`, `CREATE SHARE`, `CREATE RECIPIENT`, `CREATE PROVIDER`: Sharing and connections, as you specified (they are CREATE privileges, so not in Create).
- `MANAGE ACCESS CONTROL`: Administer. Child privilege of MANAGE for granting, ownership and ABAC policy management.
- `USE PROVIDER`, `USE RECIPIENT`, `SET SHARE PERMISSION`, `USE MARKETPLACE ASSETS`: Sharing and connections. OpenSharing and Marketplace privileges, the page groups them under 'apply only to OpenSharing or Databricks Marketplace'.
- `SELECT` appears twice: once in Read (tables, views, materialized views) and once as `SELECT` on a share in Sharing and connections. Counted once in the total.

### Other notes on section A

- The page also mentions an `ASSIGN` privilege on governed tags (in the APPLY TAG text) but links to another page and does not list it in the reference; it is not in the table.
- Securables the page lists beyond your matrix list: secret, feature, flow, external metadata, service credential, service, share, recipient (no privileges), provider (no privileges), clean room.
- Discrepancy: READ FILES and WRITE FILES appear under storage credential in the securable summary table but the detailed section says object type EXTERNAL LOCATION only. Matrix marks both.
- CREATE FOREIGN CATALOG: detailed section says object type CONNECTION; the CREATE CATALOG text says it can also be held on the metastore, but the metastore row of the securable table does not list it. Matrix marks connection only.
- WRITE FILES requires READ FILES on the same external location (page text); a WRITE FILES-only principal gets PERMISSION_DENIED.
- 'Granted on' for catalog and schema lists a privilege where the page lists it for catalog or schema (container). Inheritance to tables, views and so on is in the 'Passes down' column, not in Granted on.

## B. Matrix data

X = the page lists the privilege for that securable. Blank = not listed.

| Privilege | metastore | catalog | schema | table | view | materialized view | volume | function | model | external location | storage credential | connection | other |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `ACCESS` |  |  |  |  |  |  |  |  |  |  |  |  | service credential |
| `ALL PRIVILEGES` |  | X | X | X | X | X | X | X | X | X | X | X | feature, flow, secret, external metadata, service credential, service, clean room |
| `APPLY TAG` |  | X | X | X | X | X | X |  | X |  |  |  | external metadata, flow, secret, service (on functions: registered models only) |
| `BROWSE` |  | X |  |  |  |  |  |  |  | X |  |  | external metadata, clean room |
| `CREATE CATALOG` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE CLEAN ROOM` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE CONNECTION` | X |  |  |  |  |  |  |  |  |  |  |  | service credential |
| `CREATE EXTERNAL LOCATION` | X |  |  |  |  |  |  |  |  |  | X |  |  |
| `CREATE EXTERNAL METADATA` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE EXTERNAL TABLE` |  |  |  |  |  |  |  |  |  | X | X |  |  |
| `CREATE EXTERNAL VOLUME` |  |  |  |  |  |  |  |  |  | X |  |  |  |
| `CREATE FEATURE` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE FLOW` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE FOREIGN CATALOG` |  |  |  |  |  |  |  |  |  |  |  | X |  |
| `CREATE FOREIGN SECURABLE` |  |  |  |  |  |  |  |  |  | X |  |  |  |
| `CREATE FUNCTION` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE MANAGED STORAGE` |  |  |  |  |  |  |  |  |  | X |  |  |  |
| `CREATE MATERIALIZED VIEW` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE MODEL` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE MODEL VERSION` |  |  |  |  |  |  |  |  | X |  |  |  |  |
| `CREATE PROVIDER` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE RECIPIENT` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE SCHEMA` |  | X |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE SECRET` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE SERVICE` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE SERVICE CREDENTIAL` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE SHARE` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE STORAGE CREDENTIAL` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `CREATE TABLE` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `CREATE VOLUME` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `DELETE` |  | X | X | X |  |  |  |  |  |  |  |  |  |
| `EXECUTE` |  | X | X |  |  |  |  | X | X |  |  |  |  |
| `EXECUTE CLEAN ROOM TASK` |  |  |  |  |  |  |  |  |  |  |  |  | clean room |
| `EXTERNAL USE LOCATION` |  |  |  |  |  |  |  |  |  | X |  |  |  |
| `EXTERNAL USE SCHEMA` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `INSERT` |  | X | X | X |  |  |  |  |  |  |  |  |  |
| `MANAGE` |  | X | X | X | X | X | X | X | X | X | X | X | clean room, external metadata, feature, flow, secret, service credential, service (service appears only in the summary table) |
| `MANAGE ACCESS CONTROL` |  |  |  |  |  |  |  |  |  |  |  |  | not stated (page says "on an object") |
| `MANAGE ALLOWLIST` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `MODIFY` |  | X | X | X |  |  |  |  |  |  |  |  | external metadata |
| `MODIFY CLEAN ROOM` |  |  |  |  |  |  |  |  |  |  |  |  | clean room |
| `READ FEATURE` |  | X | X |  |  |  |  |  |  |  |  |  | feature |
| `READ FILES` |  |  |  |  |  |  |  |  |  | X | X |  |  |
| `READ FLOW` |  | X | X |  |  |  |  |  |  |  |  |  | flow |
| `READ METADATA` | X | X | X | X | X | X | X | X | X | X | X | X | clean room, external metadata, feature, flow, secret, service, service credential |
| `READ SECRET` |  | X | X |  |  |  |  |  |  |  |  |  | secret |
| `READ VOLUME` |  | X | X |  |  |  | X |  |  |  |  |  |  |
| `REFRESH` |  | X | X |  |  | X |  |  |  |  |  |  |  |
| `REFRESH FLOW` |  | X | X |  |  |  |  |  |  |  |  |  | flow |
| `SELECT` |  | X | X | X | X | X |  |  |  |  |  |  | share (grantable to a recipient) |
| `SET SHARE PERMISSION` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `UPDATE` |  | X | X | X |  |  |  |  |  |  |  |  |  |
| `USE CATALOG` |  | X |  |  |  |  |  |  |  |  |  |  |  |
| `USE CONNECTION` |  |  |  |  |  |  |  |  |  |  |  | X |  |
| `USE MARKETPLACE ASSETS` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `USE PROVIDER` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `USE RECIPIENT` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `USE SCHEMA` |  | X | X |  |  |  |  |  |  |  |  |  |  |
| `USE SHARE` | X |  |  |  |  |  |  |  |  |  |  |  |  |
| `WRITE FILES` |  |  |  |  |  |  |  |  |  | X | X |  |  |
| `WRITE FLOW` |  | X | X |  |  |  |  |  |  |  |  |  | flow |
| `WRITE SECRET` |  | X | X |  |  |  |  |  |  |  |  |  | secret |
| `WRITE VOLUME` |  | X | X |  |  |  | X |  |  |  |  |  |  |

Ownership: every securable (not a privilege, not in the matrix).

## C. Quotes

P = privileges-reference: https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/privileges-reference
C = permissions-concepts: https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/permissions-concepts

### Three-key rule
- C (Usage privileges): "For example, to perform most operations on tables, views, volumes, or functions, you need:" followed by "USE CATALOG on the parent catalog", "USE SCHEMA on the parent schema", "The specific privilege for the operation (such as SELECT, MODIFY, or EXECUTE)".
- C: "All three are required. Having only the SELECT privilege on a table is not sufficient to read it if you lack USE CATALOG or USE SCHEMA on its parent objects."
- P (USE CATALOG): "For example, to read from a table, a user needs SELECT on the table, USE CATALOG on the parent catalog, and USE SCHEMA on the parent schema."
- C: "Even if a table owner wants to share their table with other users, those users cannot access the table without USE CATALOG and USE SCHEMA privileges on the parent objects."
- C: "Because only catalog and schema owners or users with the MANAGE privilege can grant these usage privileges, this prevents table owners from granting access outside approved boundaries."
- Exception (C): "Managing an object with the MANAGE privilege is an exception, with reduced usage privilege requirements."
- Exception (P, USE CATALOG): "USE CATALOG is not required to discover or read object metadata if the user has the BROWSE privilege on that catalog."
- P: "All users have USE CATALOG on the main catalog by default."

### Inheritance
- C: "Privilege inheritance is a key feature of the Unity Catalog permissions model. When you grant a privilege on a parent object, that privilege automatically applies to all current and future child objects."
- C: "A privilege granted on a catalog applies to all schemas in that catalog, and all tables, views, volumes, and functions in those schemas"
- C: "A privilege granted on a schema applies to all tables, views, volumes, and functions in that schema"
- C: "Denials inherit downward the same way. When you deny a privilege on a parent object, that privilege is automatically denied on all current and future child objects."
- P (catalog row): "You can grant these privileges at the catalog level to apply them to current and future objects in the catalog." (schema row has the same sentence with "schema level" and "within the schema")
- C: "Ownership doesn't inherit downward in Unity Catalog. As the owner of an object, you're automatically granted all privileges on that object only. You don't automatically assume ownership of child objects created under your object. However, you do automatically get the MANAGE privilege on all new and existing child objects."

### Metastore privileges do not inherit, except READ METADATA
- C: "Privileges granted on a metastore do not inherit to child objects. Metastore-level grants control metastore-scoped operations like CREATE CATALOG and CREATE EXTERNAL LOCATION, not access to data within the metastore."
- C: "The READ METADATA privilege is an exception. When granted on a metastore, READ METADATA inherits down to all objects in the metastore, and no usage privileges (USE CATALOG or USE SCHEMA) are required to exercise it."
- P (metastore row): "When granted on the metastore, READ METADATA inherits down to all objects in the metastore. This is unlike other metastore-level privileges, which don't follow privilege inheritance."
- P (READ METADATA): "Unlike other metastore-level privileges, READ METADATA granted on the metastore also inherits down to all objects in the metastore."

### ALL PRIVILEGES exclusions
- P: "ALL PRIVILEGES does not include the EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, or READ METADATA privileges."
- P: "*To prevent accidental data exfiltration or privilege escalation, ALL PRIVILEGES does not include the EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, or READ METADATA privileges."
- P: "When listing permissions using the Databricks API or with a SHOW GRANTS command for a user with ALL PRIVILEGES, only ALL PRIVILEGES is returned, not the individual implied privileges like SELECT or MODIFY."
- P: "When ALL PRIVILEGES is revoked, both the ALL PRIVILEGES grant and any individual privileges implied by it are removed. The EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, and READ METADATA privileges are not affected."
- P: "ALL PRIVILEGES is evaluated at the time permissions checks are made. This means that as Azure Databricks releases new privileges and securable objects, an existing ALL PRIVILEGES grant automatically includes any new privileges applicable to the securable object, and all new and existing child objects."
- P (EXTERNAL USE SCHEMA): "schema owners do not have this privilege by default. Only the catalog owner can grant this privilege."
- P (EXTERNAL USE LOCATION): "external location owners do not have this privilege by default. This means that only users with the MANAGE privilege on the external location can grant this privilege."

### MANAGE semantics
- P: "Allows a user to manage privileges on, transfer ownership of, and delete an object without being the owner."
- P: "Users with MANAGE are not automatically granted all privileges on the object. They must be granted each specific privilege separately, but users with MANAGE can explicitly grant themselves these privileges."
- P: "If MANAGE is granted on a container object, the user also gets MANAGE on all child objects. For example, granting MANAGE on a catalog also explicitly grants MANAGE on all child schemas and tables."
- P: "ALL PRIVILEGES does not include the MANAGE privilege."
- C: "MANAGE on a catalog requires no usage privileges. You can manage the catalog and any schema, table, or other object within it without USE CATALOG or USE SCHEMA."
- C: "MANAGE on a schema requires USE CATALOG on the parent catalog (or ownership or MANAGE on that catalog), but not USE SCHEMA on the schema."
- C: "MANAGE on a non-container object, such as a table, view, volume, or function, requires USE CATALOG on the parent catalog and USE SCHEMA on the parent schema (or ownership or MANAGE on either parent)."
- C: "Data-access privileges such as SELECT and MODIFY still require USE CATALOG and USE SCHEMA, even for users with MANAGE."
- C: "Composite and child privileges are granted and revoked independently. Granting a composite privilege does not grant its child privileges..." ("MANAGE is a composite privilege, and READ METADATA and MANAGE ACCESS CONTROL are its children.")
- C (ownership vs MANAGE): "Because ownership doesn't inherit downward to child objects, owners still require explicit grants on those child objects." Table rows: owner "Only one principal (user, service principal, or group)"; MANAGE "Can be granted to multiple principals".

### BROWSE
- P: "The BROWSE privilege is a special privilege that allows users to discover and view metadata about objects without granting access to the underlying data."
- P: "For data objects (tables, views, volumes, functions, and secrets), BROWSE can be granted at the catalog level only. It allows you to discover and view all objects within that catalog, but it won't explicitly appear as an inherited privilege when viewing permissions on schemas and child objects in Catalog Explorer."
- P: "For external locations, external metadata, and clean rooms, you can grant BROWSE directly on the object itself."
- P: "Users with BROWSE do not need usage privileges like USE CATALOG or USE SCHEMA to discover and view metadata."
- P: "Databricks recommends granting BROWSE on catalogs to the All account users group to make data discoverable throughout your organization."
- P: Users with BROWSE can "See that an object exists", "View its name, description, and tags", "Request access to it".
- P (READ METADATA): "To let users discover objects and view basic metadata without exposing this sensitive information, grant BROWSE instead."

### NOT FOUND
- No explicit statement of inheritance for USE CATALOG, APPLY TAG, CREATE SCHEMA, EXTERNAL USE LOCATION and most non-container privileges: recorded as "not stated".
- No explicit release status (GA / generally available) label for any privilege; only Beta and Public Preview labels exist, all other privileges are "no label".
- No statement in the privilege reference of a privilege granted on a schema or catalog being listed per table/view/volume securable; those appear only via the inheritance statements above.
- MANAGE ACCESS CONTROL: the page gives no securable list ("on an object").
- Exact sentence that ownership is a "privilege" is not on the page; the page says owners have all capabilities without ALL PRIVILEGES being assigned.
