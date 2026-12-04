Title: Databricks Permissions Explained: From Metastore to Jobs

Subtitle: Learn the four layers behind every Databricks permission: identities, entitlements, Unity Catalog privileges and object permissions, with tested errors.

SEO title: Databricks Permissions Explained: From Metastore to Jobs
SEO description: Learn the four layers behind every Databricks permission: identities, entitlements, Unity Catalog privileges and object permissions, with tested errors.
Suggested slug: databricks-permissions-explained-metastore-to-jobs
Tags: Databricks, Data Engineering, Unity Catalog, Security, Governance

---

Every request in Databricks passes four layers of permissions, and each layer has its own names, roles and errors. That is why a query can be refused with a message that points at something you did not know you needed, or a job can fail although you can read the table yourself. This article lists every permission in each layer, using the names the Azure Databricks documentation uses, and then follows one request through all four layers. Everything I tested ran with test service principals, and the exact errors are in the text. The code and the test results are on GitHub: [databricks/permissions/tests](https://github.com/ven-nbondala-tf/databricks-release-lab/tree/main/databricks/permissions/tests).

## The four layers at a glance

A "no" at any layer stops the request, and the error tells you which layer said no.

| Layer | Question it answers | Where you set it |
|---|---|---|
| 1. Identities and roles | Who are you? | Account console, workspace admin settings, your identity provider |
| 2. Entitlements | What can you do in this workspace at all? | Workspace admin settings, SCIM and workspace assignment APIs |
| 3. Unity Catalog privileges | Which data can you touch? | `GRANT` and `REVOKE`, Catalog Explorer |
| 4. Workspace object permissions | What can you do with this object? | The Share or Permissions dialog of the object, or the Permissions API |

[EMBED: circuit]

## Layer 1: Identities and roles

### Identities

| Identity | What it is | Where you manage it |
|---|---|---|
| Users | People, identified by an email address | The account console (account admins). A workspace admin who adds a new user to a workspace also adds the user to the account. With automatic identity management, users sync from Microsoft Entra ID |
| Service principals, Databricks-managed | Identities for jobs, automation and CI/CD that are managed in Databricks. They authenticate with Databricks OAuth and personal access tokens | The account console and the workspace |
| Service principals, Microsoft Entra ID-managed | Identities managed in Microsoft Entra ID. They authenticate with Databricks OAuth and Microsoft Entra ID tokens | Microsoft Entra ID and Databricks |
| Account groups | Groups that can be granted Unity Catalog data access, roles on service principals and groups, and workspace permissions | The account console |
| External groups | Groups created from your identity provider and kept in sync. The docs also count them as account groups | Your identity provider |
| System groups | `account users` in the account, and `users` and `admins` in each workspace. They cannot be deleted or have their entitlement grants modified | Databricks |
| Workspace-local groups (legacy) | Groups that cannot be assigned to other workspaces, granted access to Unity Catalog data, or assigned account-level roles | The Workspace Groups API in a federated workspace |

I tested the last row. I created a workspace group through the SCIM API and used it in a `GRANT`. The statement failed with `[ErrorClass=PRINCIPAL_DOES_NOT_EXIST.PRINCIPAL_DOES_NOT_EXIST] Could not find principal with name perm-test-group.` Unity Catalog does not see a group that exists only in one workspace, so grants and ownership need account groups.

### Roles

| Role | What it can do | What it cannot do |
|---|---|---|
| Account admin | Manages the account: creates and links metastores, creates workspaces, assigns the account admin and workspace admin roles, can assign the optional metastore admin role, enables system tables and previews | "Other account admins do not have access to the workspace by default, but they can grant themselves or any user the workspace admin role." |
| Workspace admin (a member of the `admins` group) | Manages one workspace: its users and groups, compute and cluster policies, workspace settings, job ownership and run as. Has `CAN MANAGE` on all objects in the workspace | "Workspace admins can create objects but cannot make grants on or change ownership of existing objects they do not own." The docs also say "Initially, users have no access to data in a metastore." |
| Metastore admin (optional) | Manages one metastore: holds default privileges such as `CREATE CATALOG`, `CREATE EXTERNAL LOCATION` and `CREATE SHARE`, and can grant on or transfer ownership of any object in the metastore | "There is no direct access by default." Data access is indirect, because it can transfer ownership to itself, and grants are audit-logged |
| Marketplace admin | Manages the account's Databricks Marketplace provider profile and listings, and is needed for the Provider console | Cannot be assigned to groups in the account console |
| Billing admin | "View budgets and manage the serverless usage policies across account." | Cannot be assigned to groups in the account console |
| Service principal manager | "Allows you to manage roles on a service principal." | Does not inherit the service principal user role. You must assign it explicitly to run jobs as the service principal |
| Service principal user | "Allows workspace users to run jobs as the service principal." The job runs with the identity of the service principal | The docs advise against granting it to the workspace `users` group, because every member could then run jobs as the service principal |
| Group manager (the `Manage` permission on a group) | Manages group membership, deletes the group, grants `Manage` and `Assume` on the group | Not stated in the docs |

## Layer 2: Entitlements

Entitlements decide what an identity can do in a workspace at all. The entitlements page says "Entitlements are available only in the Premium plan." The documentation lists five, and a user needs at least one access entitlement to enter a workspace.

| Entitlement (UI name) | API name | What it allows | Default for new workspaces |
|---|---|---|---|
| Workspace access | `workspace-access` | Creating and using core workspace features: notebooks, jobs, models and pipelines | Held by `admins` and cannot be removed. The `users` group has none under the new behavior |
| Databricks SQL access | `databricks-sql-access` | Creating and using Databricks SQL features (dashboards, queries, Genie Agents) and using SQL warehouses | Held by `admins`. The `users` group has none under the new behavior |
| Consumer access | `workspace-consume` | Using Genie Agents, Databricks Apps and other resources the user already has permission to, and eligibility for SQL warehouse access from BI tools. It cannot view SQL warehouses or query history and gives no permission on data, compute or objects | Held by `admins`. The `users` group has none under the new behavior |
| Allow unrestricted cluster creation | `allow-cluster-create` | Creating unrestricted clusters | Held by `admins` and cannot be removed |
| Allow pool creation | `allow-instance-pool-create` | Creating instance pools | Held by `admins` and cannot be removed |

The default changed. The docs describe a new behavior where the `users` group has no entitlements, the `admins` group has all of them and both are locked, and you choose the entitlements when you add each principal. The migration page gives this timeline: opt-in on `2026-06-15`, automatic enabling on `2026-07-27` for workspaces that had not opted in or out, and enforcement for all workspaces on `September 14, 2026`. The docs say it does not apply to Azure Government. The pages disagree: the entitlements page still describes `users` as holding workspace access and Databricks SQL access, while the groups page and the migration page say it holds none, and one page words the date in the future tense. Check Settings, Advanced, Access control in your own workspace to see which behavior it shows.

I tested the entitlement that matters most for queries. A service principal with only `workspace-access` that called the SQL API got HTTP 403: `This API is disabled for users without the databricks-sql-access or workspace-consume entitlements. Contact your administrator for more information.` After I added `databricks-sql-access`, the token it already held kept getting the same 403. A token issued after the change worked, and a service principal created with the entitlement worked on its first token. After you change an entitlement, get a new token.

A workspace admin has all the entitlements and still no data access. A test service principal in the `admins` group failed with `does not have USE CATALOG on Catalog` with no Unity Catalog privileges, with `does not have SELECT on Table` once it had `USE CATALOG` and `USE SCHEMA`, and with `PERMISSION_DENIED: Principal '<name>' does not have MANAGE on Table '<catalog>.<schema>.<table>'.` when it tried to grant itself `SELECT`.

## Layer 3: Unity Catalog privileges

Unity Catalog answers "which data can you touch". Objects are securables in a hierarchy: the metastore holds catalogs, a catalog holds schemas, and a schema holds tables, views, materialized views, streaming tables, metric views, volumes, functions and registered models. Storage credentials, external locations, connections, service credentials, shares, recipients, providers and clean rooms sit directly under the metastore. "When you grant a privilege on a parent object, that privilege automatically applies to all current and future child objects." To read a table you need three things, and "All three are required": `USE CATALOG` on the catalog, `USE SCHEMA` on the schema and `SELECT` on the table. Privileges granted on the metastore do not inherit to child objects, with one exception: `READ METADATA` inherits to all objects in the metastore.

[EMBED: inheritance]

[image: unity-catalog-hierarchy.png | Caption: The Unity Catalog securables. Catalogs and schemas hold the data objects. | Alt: A hierarchy diagram. The metastore contains storage credentials, which contain external locations, a group of connections, service credentials, shares, recipients, providers and clean rooms, and catalogs. A catalog contains schemas. A schema contains tables, views, materialized views, streaming tables and metric views, volumes, and functions and registered models.]

I tested inheritance. After `GRANT SELECT ON SCHEMA`, a table created later in that schema was readable by the service principal with no new grant (1 row returned).

### Privileges by purpose

The tables use the names and descriptions on the privileges reference page. "Passes down to children" says whether a grant on a catalog or schema reaches the objects below it, as the page states it; "Not stated" means the page does not say. Release labels are the page's own. The page labels `INSERT`, `UPDATE`, `DELETE` and the flow privileges Beta and one tagging privilege Public Preview. No privilege carries a GA label.

#### Access

| Privilege | Granted on | What it allows | Passes down to children |
|---|---|---|---|
| `USE CATALOG` | catalog | Required to interact with any object inside a catalog. Does not itself grant access to data. | Not stated |
| `USE SCHEMA` | catalog, schema | Required to interact with any object inside a schema. Does not itself grant access to data. | Yes |
| `BROWSE` | catalog, external location, external metadata, clean room | Discover objects, view their metadata, and request access to them without needing USE CATALOG or USE SCHEMA. Granted at the catalog level. | Yes |
| `READ METADATA` | metastore, catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential, connection, clean room, external metadata, feature, flow, secret, service, service credential | View all owner-visible metadata for an object, including permissions, row filters, column masks, and ABAC policies, without the ability to modify it or read its data. A child of MANAGE. | Yes |
| `EXTERNAL USE SCHEMA` | catalog, schema | Obtain a temporary credential to access Unity Catalog tables from an external processing engine via open APIs or Iceberg REST APIs. | Yes |
| `EXTERNAL USE LOCATION` | external location | Obtain a temporary credential to access a Unity Catalog external location from an external processing engine. | Not stated |

#### Read

| Privilege | Granted on | What it allows | Passes down to children |
|---|---|---|---|
| `SELECT` | catalog, schema, table, view, materialized view, share (grantable to a recipient) | Query data from a table, view, materialized view, or OpenSharing share. | Yes |
| `READ VOLUME` | catalog, schema, volume | Read files and directories stored inside a volume. | Yes |
| `READ FILES` | external location, storage credential | Read files directly from a cloud storage path configured as an external location. | Not stated |
| `EXECUTE` | catalog, schema, function, model | Invoke a function or load a registered model for inference. Also lets you view function definitions and model metadata. | Yes |
| `READ FEATURE` | catalog, schema, feature | Read a feature's metadata and materialized data, and use it for model inference and training. | Yes |
| `READ FLOW` | catalog, schema, flow | Describe a flow and read its definition and state. Beta. | Yes |
| `READ SECRET` | catalog, schema, secret | Retrieve a secret value from a notebook or job. | Yes |
| `ACCESS` | service credential | Use a service credential to access an external service. | Not stated |
| `EXECUTE CLEAN ROOM TASK` | clean room | Run notebooks and view details in a clean room. | Not stated |

#### Write

| Privilege | Granted on | What it allows | Passes down to children |
|---|---|---|---|
| `MODIFY` | catalog, schema, table, external metadata | Insert, update, and delete data in a table. Its children `INSERT`, `UPDATE` and `DELETE` are Beta. | Yes |
| `INSERT` | catalog, schema, table | Add new data to a table. Beta. | Yes |
| `UPDATE` | catalog, schema, table | Modify existing data in a table. Beta. | Yes |
| `DELETE` | catalog, schema, table | Delete data from a table. Beta. | Yes |
| `WRITE VOLUME` | catalog, schema, volume | Add, modify, or delete files inside a volume. | Yes |
| `WRITE FILES` | external location, storage credential | Write files directly to a cloud storage path configured as an external location. | Not stated |
| `REFRESH` | catalog, schema, materialized view | Manually trigger a refresh of a materialized view. | Yes |
| `REFRESH FLOW` | catalog, schema, flow | Refresh a flow. Beta. | Yes |
| `WRITE FLOW` | catalog, schema, flow | Reset or rewind a flow's streaming checkpoint. Beta. | Yes |
| `WRITE SECRET` | catalog, schema, secret | Update a secret value, without access to the current value. | Yes |
| `MODIFY CLEAN ROOM` | clean room | Update a clean room's data assets, notebooks, and comments. | Not stated |

#### Create

| Privilege | Granted on | What it allows | Passes down to children |
|---|---|---|---|
| `CREATE CATALOG` | metastore | Create a catalog in the metastore. | No |
| `CREATE CLEAN ROOM` | metastore | Create a clean room for multi-party collaboration without sharing underlying data. | No |
| `CREATE CONNECTION` | metastore, service credential | Create a connection to an external database for Lakehouse Federation. | No |
| `CREATE EXTERNAL LOCATION` | metastore, storage credential | Create an external location that associates a cloud storage path with a storage credential. Required on both the metastore and the storage credential. | No |
| `CREATE EXTERNAL METADATA` | metastore | Create external metadata objects for use in custom data lineage configurations. | No |
| `CREATE EXTERNAL TABLE` | external location, storage credential | Create external tables at a specific cloud storage path using an external location or storage credential. | Not stated |
| `CREATE EXTERNAL VOLUME` | external location | Create external volumes using an external location. | Not stated |
| `CREATE FEATURE` | catalog, schema | Create a feature in a schema. | Yes |
| `CREATE FLOW` | catalog, schema | Create a flow in a schema. Granted at the catalog or schema level. Beta. | Yes |
| `CREATE FOREIGN SECURABLE` | external location | Specify authorized cloud storage paths when creating a foreign catalog. | Not stated |
| `CREATE FUNCTION` | catalog, schema | Create functions in a schema. | Yes |
| `CREATE MANAGED STORAGE` | external location | Set a custom storage location for managed tables at the catalog or schema level, overriding the metastore default. | Not stated |
| `CREATE MATERIALIZED VIEW` | catalog, schema | Create materialized views in a schema. | Yes |
| `CREATE MODEL` | catalog, schema | Create MLflow registered models in a schema. | Yes |
| `CREATE MODEL VERSION` | model | Register a new version of an existing MLflow registered model. | Not stated |
| `CREATE SCHEMA` | catalog | Create a schema in a catalog. | Not stated |
| `CREATE SECRET` | catalog, schema | Create a secret in a schema. Granted at the catalog or schema level. | Yes |
| `CREATE SERVICE` | catalog, schema | Create a service (model service, model provider service, MCP service, or agent service) in a schema. | Yes |
| `CREATE SERVICE CREDENTIAL` | metastore | Create a service credential in the metastore. | No |
| `CREATE STORAGE CREDENTIAL` | metastore | Create a storage credential in the metastore. | No |
| `CREATE TABLE` | catalog, schema | Create tables or views in a schema. | Yes |
| `CREATE VOLUME` | catalog, schema | Create volumes in a schema. | Yes |

#### Administer

| Privilege | Granted on | What it allows | Passes down to children |
|---|---|---|---|
| `MANAGE` | catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential, connection, clean room, external metadata, feature, flow, secret, service credential, service (service appears only in the summary table) | Manage privileges, transfer ownership, rename, and drop an object. | Yes |
| `ALL PRIVILEGES` | catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential, connection, feature, flow, secret, external metadata, service credential, service, clean room | Perform all capabilities on an object and its children. ALL PRIVILEGES does not include the EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, or READ METADATA privileges. | Yes |
| `APPLY TAG` | catalog, schema, table, view, materialized view, volume, model, external metadata, flow, secret, service (on functions: registered models only) | Add and edit tags on an object. For tables and views, also enables column tagging. For registered models, also enables version tagging. Public Preview. | Not stated |
| `MANAGE ACCESS CONTROL` | not stated (page says "on an object") | Manage privileges, ownership, and access control policies on an object. A child of MANAGE. This privilege can be denied through an ABAC DENY policy, but not granted. | Not stated |
| Ownership (not a privilege) | every securable object | Owner has all capabilities on the object and can manage all child objects, grant and revoke privileges, transfer ownership and drop it; ALL PRIVILEGES and MANAGE are not explicitly assigned to owners. | No |

#### Sharing and connections

| Privilege | Granted on | What it allows | Passes down to children |
|---|---|---|---|
| `USE CONNECTION` | connection | List and view connection details. Required to use remote_query against an external database. | Not stated |
| `CREATE FOREIGN CATALOG` | connection | Create foreign catalogs using a Lakehouse Federation connection. | Not stated |
| `CREATE SHARE` | metastore | Create an OpenSharing share in the metastore. | No |
| `CREATE RECIPIENT` | metastore | Create an OpenSharing recipient object in the metastore. | No |
| `CREATE PROVIDER` | metastore | Create an OpenSharing provider object in the metastore. | No |
| `USE SHARE` | metastore | View OpenSharing shares and their assets as a provider user. | No |
| `SELECT` (on a share) | share (can be granted to RECIPIENT) | When applied to a share, allows a recipient to select from the share. | Not stated |
| `MANAGE ALLOWLIST` | metastore | Add or modify allowed paths for init scripts, JARs, and Maven coordinates on Unity Catalog-enabled clusters. | No |
| `USE PROVIDER` | metastore | View OpenSharing providers in the metastore and mount shared catalogs as a recipient user. | No |
| `USE RECIPIENT` | metastore | View OpenSharing recipients and their shares as a provider user. | No |
| `SET SHARE PERMISSION` | metastore | Grant an OpenSharing recipient access to a share. | No |
| `USE MARKETPLACE ASSETS` | metastore | Get or request access to data products shared in Databricks Marketplace. | No |

### Which privilege applies to which securable

[image: privilege-matrix.png | Caption: Which privileges can be granted on which securables, as the privileges reference lists them. | Alt: A matrix with one row for each Unity Catalog privilege and one column for each of twelve securables: metastore, catalog, schema, table, view, materialized view, volume, function, model, external location, storage credential and connection. A dot marks each securable where the page lists the privilege.]

### What I tested and what the docs add

Ownership. Every securable has an owner, and the principal that creates an object becomes its owner. Ownership does not inherit downward. An owner can do everything on the object without an explicit grant, and `SHOW GRANTS` does not list it: for a table I made a service principal the owner of, `SHOW GRANTS ON TABLE` returned nothing. An owner still needs the usage privileges. With no `USE CATALOG` or `USE SCHEMA`, the owner got `does not have USE CATALOG on Catalog`. With those two only, it could `SELECT` and `INSERT` on its own table and could not read a table it does not own (`does not have SELECT on Table`). The docs disagree with themselves here. The permissions concepts page has a table row "Requires usage privileges" with "No" for the owner, and the sentence after the table says owners need "the appropriate usage privileges on the object's parent containers". My test agrees with the sentence. A group can own an object (I could not test it, see the layer 1 test).

`ALL PRIVILEGES` and `MANAGE`. "ALL PRIVILEGES does not include the EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, or READ METADATA privileges." `MANAGE` lets you manage privileges on an object, transfer its ownership and delete it without being the owner, and "Users with MANAGE are not automatically granted all privileges on the object", although they "can explicitly grant themselves these privileges". I tested the other side: a workspace admin without `MANAGE` could not grant itself `SELECT` (`does not have MANAGE on Table`).

`BROWSE`. It lets you see that an object exists and read its basic metadata, with no data access. It needs a request that asks for it. In the REST API, listing the tables as a principal with only `BROWSE` failed with HTTP 403 `PERMISSION_DENIED ... does not have USE CATALOG` until the request used `include_browse=true`. Then it returned the four table names, and one table showed its 3 columns with `browse_only: true`. A SQL query on `information_schema.tables` with only `BROWSE` failed with `does not have USE CATALOG on Catalog`, and with `BROWSE`, `USE CATALOG` and `USE SCHEMA` but no `SELECT` the data query failed with `does not have SELECT on Table`.

Workspace bindings. A catalog, a storage credential or an external location can be bound to specific workspaces. The default is open: accessible from all workspaces in the metastore. Only catalogs can be bound read-only. A metastore admin, the owner or a principal with `MANAGE` sets the bindings. The docs give no release label for bindings, and I did not test them.

Row filters and column masks. I set a row filter (`region = 'North'`) and a column mask on a copy of the table. A service principal with `SELECT` only saw 2 rows, both North, with the `amount` column `NULL`. The owner saw the same 2 rows with the amounts visible (900.00 and 500.00): the filter applies to the owner too, and the mask function decides who sees values. The docs say you cannot apply row filters or column masks to a view, and the page for them carries no release label.

ABAC. Attribute-based access control policies are created with `CREATE POLICY` and need `MANAGE` or ownership at the level where you attach them. I did not test them. The docs label policies on views Beta, and they label metastore-level policies, identity and context attributes and `DENY` policies Beta. Row filter and column mask policies on tables carry no label. You cannot apply ABAC policies to metric views, and a metric view cannot be materialized if the view or a source uses row filters, column masks or ABAC.

## Layer 4: Workspace object permissions

Workspace objects have access control lists. Each table lists the levels as the access control lists page orders them, lowest to highest, except jobs and SQL warehouses. For those two I list the levels in the order the Permissions dialog in my workspace shows them, and I say where it differs from the docs. Every object except secret scopes also has `NO PERMISSIONS` as its first level. Workspace admins have `CAN MANAGE` on all objects in their workspace, and users have `CAN MANAGE` on the objects they create. "Objects in a folder inherit all permissions settings of that folder": for example, a user with `CAN RUN` on a folder has `CAN RUN` on the alerts in it. The docs add that account group membership will also affect workspace object permissions in an upcoming release.

### Jobs

| Level | What it allows |
|---|---|
| `CAN VIEW` | View job details and settings; view results |
| `CAN MANAGE RUN` | Adds: view Spark UI and logs of a job run; run now; run now with different parameters; cancel run |
| `CAN MANAGE` | Adds: delete job; modify permissions |
| `IS OWNER` | Same abilities as `CAN MANAGE` in the matrix |

The dropdown in the Job details panel ("Edit permissions") shows exactly these four levels, in this order: Can View, Can Manage Run, Can Manage, Is Owner. The docs matrix orders them `CAN VIEW`, `CAN MANAGE RUN`, `CAN EDIT`, `IS OWNER`, `CAN MANAGE`, so `IS OWNER` comes before `CAN MANAGE` there and after it in the dialog. `CAN EDIT` ("Adds: edit job settings") is in Beta, only for jobs in workspace folders with the Jobs & Pipelines in folders preview enabled, and it was not in my dialog. The creator of a job has `IS OWNER`, a job has one owner, and a group cannot be the owner.

I tested one level. A service principal with `CAN VIEW` on a job could read its settings (HTTP 200 on `GET /api/2.2/jobs/get`), and `POST /api/2.2/jobs/run-now` returned HTTP 403: `User <id> does not have Manage Run or Owner or Admin permissions on job <id>`. `CAN VIEW` shows a job. It does not run it.

### SQL warehouses

| Level | What it allows |
|---|---|
| `CAN USE` | Start the warehouse; view warehouse details; run queries. It cannot view warehouse queries or the monitoring tab |
| `CAN VIEW` | View warehouse details; view warehouse queries; view the monitoring tab |
| `CAN MONITOR` | Adds: start the warehouse; run queries |
| `CAN MANAGE` | Adds: stop, delete and edit the warehouse; modify permissions |
| `IS OWNER` | Same abilities as `CAN MANAGE` in the matrix |

The permission dropdown in my workspace shows Can use, Can view, Can monitor and Can manage, in that order, and a Remove option. It did not show `IS OWNER`. The docs matrix orders the levels `CAN VIEW`, `CAN MONITOR`, `CAN USE`, `IS OWNER`, `CAN MANAGE`. The docs give no release label for these levels.

### Dashboards

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | View dashboard, results and datasets; interact with widgets; refresh the dashboard; clone dashboard |
| `CAN RUN` | Same abilities as `CAN VIEW` in the matrix |
| `CAN EDIT` | Adds: edit dashboard; publish dashboard snapshot |
| `CAN MANAGE` | Adds: modify permissions; delete dashboard |

In the workspace UI the view-only level is `CAN VIEW`, and the Permissions API calls it `CAN READ`. In the matrix `CAN RUN` and `CAN VIEW` have the same abilities.

### Genie Agents

| Level | What it allows |
|---|---|
| `CAN VIEW` | See in Genie Agent list; ask questions; provide response feedback; upload files to a conversation |
| `CAN RUN` | Same abilities as `CAN VIEW` ("For a Genie Agent, CAN VIEW and CAN RUN grant the same abilities.") |
| `CAN EDIT` | Adds: add or edit instructions; add or edit sample questions; add or remove included tables |
| `CAN MANAGE` | Adds: monitor a space; modify permissions; delete space; view other users' conversations |

The page says `CAN VIEW` and `CAN RUN` grant the same abilities for a Genie Agent.

### Notebooks and files

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | View cells; comment; run using %run or notebook workflows |
| `CAN RUN` | Adds: attach and detach notebooks; run commands |
| `CAN EDIT` | Adds: edit cells |
| `CAN MANAGE` | Adds: modify permissions |

Files use the same levels and abilities as notebooks in the docs. The `CAN VIEW` and `CAN READ` naming note applies.

### Folders

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | View objects in folder (listing objects is allowed even with `NO PERMISSIONS`) |
| `CAN EDIT` | Adds: clone and export items |
| `CAN RUN` | Same abilities as `CAN EDIT` plus: run objects in the folder |
| `CAN MANAGE` | Adds: create, import, and delete items; move and rename items; modify permissions |

The matrix puts `CAN EDIT` before `CAN RUN` for folders.

### Compute

| Level | What it allows |
|---|---|
| `CAN VIEW` | View Spark UI; view compute metrics |
| `CAN ATTACH TO` | Adds: attach notebook to compute |
| `CAN RESTART` | Adds: terminate compute; start and restart compute |
| `CAN MANAGE` | Adds: view driver logs (see note); edit compute; attach library to compute (see note); resize compute; modify permissions |

`CAN VIEW` is in Beta and needs the Can view compute permission workspace preview, which workspace admins manage from the Previews page.

### Lakeflow pipelines

| Level | What it allows |
|---|---|
| `CAN VIEW` | View pipeline details and list pipeline; view Spark UI and driver logs |
| `CAN RUN` | Adds: start and stop a pipeline update; stop pipeline clusters directly |
| `CAN EDIT` | Adds: edit pipeline settings |
| `CAN MANAGE` | Adds: delete the pipeline; purge runs and experiments; modify permissions |
| `IS OWNER` | Same abilities as `CAN MANAGE` in the matrix |

`CAN EDIT` is in Beta and only for pipelines in workspace folders, with the folders preview enabled. For pipelines the docs list `IS OWNER` after `CAN MANAGE`.

### Queries

| Level | What it allows |
|---|---|
| `CAN VIEW` | View own queries; see in query list; view query text; view query result |
| `CAN RUN` | Adds: refresh query result (or choose different parameters); include the query in a dashboard; change SQL warehouse or data source |
| `CAN EDIT` | Adds: edit query text |
| `CAN MANAGE` | Adds: modify permissions; delete query |

### Alerts

| Level | What it allows |
|---|---|
| `CAN RUN` | See in alert list; view alert and result; manually trigger alert run; subscribe to notifications |
| `CAN MANAGE` | Adds: edit alert; modify permissions; delete alert |

Alerts have no `CAN VIEW` level.

### Secret scopes

| Level | What it allows |
|---|---|
| `READ` | Read the secret scope; list secrets in the scope |
| `WRITE` | Adds: write to the secret scope |
| `MANAGE` | Adds: modify permissions |

Secret scopes have no `NO PERMISSIONS` level.

[image: workspace-permissions-cheat-sheet.png | Caption: Permission levels for workspace objects, lowest to highest, as the documentation lists them. | Alt: A table with one row for each object type and its permission levels in order. For example, jobs go from no permissions through can view, can manage run, can edit, is owner and can manage, and SQL warehouses go from no permissions through can view, can monitor, can use and is owner to can manage.]

## One request through all four layers

An analyst opens a dashboard that reads a table.

1. Who? The analyst is a user in the account, and a member of a group such as `analysts`. The group is what the grants are given to.
2. What can they do here? The analyst needs a workspace entitlement. Databricks SQL access lets them use dashboards and query SQL warehouses. Consumer access covers resources the analyst already has permission to, such as shared apps and Genie Agents, but cannot view SQL warehouses.
3. Which data? The data privileges are `USE CATALOG` on the catalog, `USE SCHEMA` on the schema and `SELECT` on the table, or the dashboard runs with credentials that have them.
4. What can they do with the dashboard? They need `CAN VIEW` (the API calls it `CAN READ`) on the dashboard, The dashboard runs on compute through its publisher's credentials, so the analyst doesn't need their own warehouse permission to view it.

I ran the same query as a test service principal and added one thing at a time. The errors, in order:

| What was missing | What the request returned |
|---|---|
| The SQL entitlement | HTTP 403 `This API is disabled for users without the databricks-sql-access or workspace-consume entitlements. Contact your administrator for more information.` |
| `USE CATALOG` | `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal '<name>' does not have USE CATALOG on Catalog '<catalog>'. SQLSTATE: 42501` |
| `USE SCHEMA` | `... does not have USE SCHEMA on Schema '<catalog>.<schema>'. SQLSTATE: 42501` |
| `SELECT` | `... does not have SELECT on Table '<catalog>.<schema>.<table>'. SQLSTATE: 42501` |
| Nothing missing | The query succeeded |

The permission on the warehouse sits between the entitlement and the data. I could not show its error, because the starter warehouse gives the `users` group `CAN USE` by default, and I did not change the shared warehouse. The documentation lists `CAN USE` as the level that lets you run queries on a warehouse.

The entitlement behaves in one more way that surprises people: after I added `databricks-sql-access` to the service principal, the token it already held kept getting the same 403. A token issued after the change worked. After you change an entitlement, sign in again or get a new token.

## Where the layers meet

### A job runs as an identity, not as the person who starts it

A job has two sets of permissions: job permissions that decide who can view, run and manage it, and the run as identity that decides what it can read. If person A creates a job, person B is set as run as, and person C starts it, the job runs with person B's privileges. The creator is the run as identity by default.

I tested it. A service principal created a notebook job that reads a table, so the job runs as that principal. The person starting the job could read the table directly. Run as a principal with `USE CATALOG` and `USE SCHEMA` but no `SELECT`, the run failed: `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal '<service principal>' does not have SELECT on Table '<catalog>.<schema>.<table>'. SQLSTATE: 42501`. After `SELECT` was granted to the run as principal, the next run succeeded. Grant data privileges to the identity that runs the job.

To change run as, you need `CAN MANAGE` or `IS OWNER` on the job, and the service principal user role on the service principal. A group can be the run as identity only if it is an account group assigned to the workspace. Someone who edits a job's tasks changes the code that runs with the run as identity's privileges.

### Dashboards: whose data permissions?

A published dashboard has two credential options. With Share data permissions (the default), viewers run queries with the publisher's data permissions, which "might expose data to users who have not been granted direct access to it". With Individual data permissions, viewers run queries with their own credentials and need access to the data. Compute access always comes from the publisher's credentials. Row filters and column masks are enforced per viewer only with individual data permissions. I could not test what a viewer without table access sees, because it needs a second person to open a published dashboard.

### Warehouses, Genie and queries

- Access to a SQL warehouse (`CAN USE`) and access to a table are separate. To run your own queries you need both. A published dashboard runs on compute through its publisher's credentials.
- A Genie Agent uses two credentials: the compute of the author who configured it, and the end user's own Unity Catalog identity for data. A question about data the user cannot read returns an empty response.
- In the new SQL editor the viewer's credential runs a query. Legacy alerts and jobs can use the owner's credential.

## Troubleshooting: I can't read, run or see X

Check the layers in this order. Each step names the error to look for.

1. Entitlement: HTTP 403 `This API is disabled for users without the databricks-sql-access or workspace-consume entitlements`. Add the entitlement, then get a new token.
2. Compute access: you cannot use the warehouse or cluster. Check `CAN USE` on the warehouse or `CAN ATTACH TO` on the cluster.
3. `USE CATALOG`: `does not have USE CATALOG on Catalog`.
4. `USE SCHEMA`: `does not have USE SCHEMA on Schema`.
5. `SELECT`, direct or inherited: `does not have SELECT on Table`. Run `SHOW GRANTS ON TABLE` and check the schema and catalog too.
6. Workspace binding: the catalog is bound to other workspaces.
7. Row filter or column mask: you see fewer rows or NULL values, with no error.
8. Whose identity reads: for a job, check the run as identity. For a dashboard, check the credential option. For a view, check the owner's privileges on the sources.
9. Object permission: for a job or dashboard, check the permission level, for example `CAN VIEW` does not run a job.

## Things to know

- Entitlements, privileges and object permissions are separate. Having one does not give you the others.
- A workspace admin is not a data admin. Give data privileges through Unity Catalog.
- Owners need `USE CATALOG` and `USE SCHEMA`. The permissions page of the documentation is inconsistent about this, and the test shows they are needed.
- A new entitlement applies to a new token.
- Workspace groups do not work in `GRANT`. Use account groups.
- `BROWSE` needs `include_browse=true` in the API.
- `INSERT`, `UPDATE` and `DELETE` on tables are in Beta.
- Row filters apply to owners too.
- The documentation changes. The Genie spaces are now called Genie Agents, and the entitlement pages are being updated, so check the page for your workspace.

## Best practices

- Grant to groups, not to users.
- Run jobs as service principals, and give those service principals only the data privileges the job needs.
- Grant the minimum privileges, and grant high in the tree (catalog or schema) only on purpose, because it covers every current and future object below.
- Use `MANAGE` for people who administer an object, and `ALL PRIVILEGES` sparingly.
- Check `SHOW GRANTS` on the object, its schema and its catalog when access is unexpected.
- Review run as identities and dashboard credential settings, because they decide whose permissions a request uses.

## Summary

Every Databricks request passes four layers: your identity, your entitlements, your Unity Catalog privileges and your object permissions. A no at any layer stops it, and the error names the layer. Check them in order, and give a job or dashboard the privileges of the identity that runs it.

Which layer causes most of your permission errors?

## References

- [Users, groups and service principals](https://learn.microsoft.com/en-us/azure/databricks/admin/users-groups/)
- [Entitlements](https://learn.microsoft.com/en-us/azure/databricks/security/auth/entitlements)
- [Unity Catalog privileges and securable objects](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/privileges-reference)
- [Manage privileges in Unity Catalog](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/)
- [Admin privileges in Unity Catalog](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/manage-privileges/admin-privileges)
- [Limit catalog access to specific workspaces](https://learn.microsoft.com/en-us/azure/databricks/catalogs/binding)
- [Row filters and column masks](https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/filters-and-masks/)
- [Access control lists](https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/)
- [Jobs privileges and run as](https://learn.microsoft.com/en-us/azure/databricks/jobs/privileges)
- [Share a dashboard](https://learn.microsoft.com/en-us/azure/databricks/dashboards/share/)
- [Set up Genie Agents](https://learn.microsoft.com/en-us/azure/databricks/genie-agents/set-up)
