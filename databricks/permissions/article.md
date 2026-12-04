Title: Databricks Permissions Explained: From Metastore to Jobs

Subtitle: Learn the four layers behind every Databricks permission: identities, entitlements, Unity Catalog privileges and object permissions, with tested errors.

SEO title: Databricks Permissions Explained: From Metastore to Jobs
SEO description: Learn the four layers behind every Databricks permission: identities, entitlements, Unity Catalog privileges and object permissions, with tested errors.
Suggested slug: databricks-permissions-explained-metastore-to-jobs
Tags: Databricks, Data Engineering, Unity Catalog, Security, Governance

---

Databricks permissions fail in ways that are hard to read: a query is refused, a job fails although you can read the table yourself, or an admin cannot see a table that everyone else can. The reason is that every request passes through four separate layers, and each layer has its own roles, names and errors. This guide answers four questions in order (who are you, what can you do in this workspace at all, which data can you touch, and what can you do with this object), lists the exact names the documentation uses, and shows what each missing layer looks like, tested with test service principals. The complete code for this guide is on GitHub: [databricks/permissions](https://github.com/ven-nbondala-tf/databricks-release-lab/tree/main/databricks/permissions).

[ANIMATION: four layers]

## What are the four layers

Every request is checked against four questions, in this order. A "no" at any layer stops the request, and the error tells you which layer said no.

| Layer | The question | What decides it | Where you set it |
|---|---|---|---|
| 1. Identity | Who are you? | Users, groups, service principals, and account roles | Account console and workspace admin settings |
| 2. Entitlements | What can you do in this workspace at all? | Workspace entitlements, workspace admin role | Workspace admin settings |
| 3. Unity Catalog | Which data can you touch? | Privileges on catalogs, schemas, tables and other securables | `GRANT` and `REVOKE`, Catalog Explorer |
| 4. Workspace objects | What can you do with this object? | Permission levels on jobs, dashboards, warehouses, notebooks and more | The Share or Permissions dialog, or the Permissions API |

## One request through all four layers

An analyst opens a dashboard that reads a table.

1. Who? The analyst is a user in the account, and a member of a group such as `analysts`. The group is what the grants are given to.
2. What can they do here? The analyst needs a workspace entitlement. Databricks SQL access lets them use dashboards and query SQL warehouses. Consumer access covers resources the analyst already has permission to, such as shared apps and Genie Agents, but cannot view SQL warehouses.
3. Which data? The data privileges are `USE CATALOG` on the catalog, `USE SCHEMA` on the schema and `SELECT` on the table, or the dashboard runs with credentials that have them.
4. What can they do with the dashboard? They need `CAN VIEW` (the API calls it `CAN READ`) on the dashboard, The dashboard runs on compute through its publisher's credentials, so the analyst doesn't need their own warehouse permission to view it.

We ran the same query as a test service principal and added one thing at a time. The errors, in order:

| What was missing | What the request returned |
|---|---|
| The SQL entitlement | HTTP 403 `This API is disabled for users without the databricks-sql-access or workspace-consume entitlements. Contact your administrator for more information.` |
| `USE CATALOG` | `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal '<name>' does not have USE CATALOG on Catalog '<catalog>'. SQLSTATE: 42501` |
| `USE SCHEMA` | `... does not have USE SCHEMA on Schema '<catalog>.<schema>'. SQLSTATE: 42501` |
| `SELECT` | `... does not have SELECT on Table '<catalog>.<schema>.<table>'. SQLSTATE: 42501` |
| Nothing missing | The query succeeded |

The permission on the warehouse sits between the entitlement and the data. We could not show its error, because the starter warehouse gives the `users` group `CAN USE` by default, and we did not change the shared warehouse. The documentation lists `CAN USE` as the level that lets you run queries on a warehouse.

The entitlement behaves in one more way that surprises people: after we added `databricks-sql-access` to the service principal, the token it already held kept getting the same 403. A token issued after the change worked. After you change an entitlement, sign in again or get a new token.

## When to use this guide

Use it when a request is refused and you do not know which layer refused it, when you design access for a new team, and when you review who can do what. It is a reference, so read the layer you need. The troubleshooting checklist near the end puts the layers in the order to check them.

## Prerequisites

- A workspace with Unity Catalog.
- For the examples: permission to create a schema and a table, and to create groups or service principals.
- Entitlements need the Premium plan.

## Step-by-step guide: give a new analyst access

The steps follow the four layers. Replace the placeholders in angle brackets with your own names.

**Step 1: Put the person in a group**

Grant to groups, not to single users. Create the group in the account, so Unity Catalog can see it, and add the analyst.

**Step 2: Give the group an entitlement**

In the workspace settings, open the group's entitlements and turn on Databricks SQL access, so the group can use dashboards and SQL warehouses.

**Step 3: Grant the data privileges**

```sql
GRANT USE CATALOG ON CATALOG <catalog> TO `analysts`;
GRANT USE SCHEMA ON SCHEMA <catalog>.<schema> TO `analysts`;
GRANT SELECT ON TABLE <catalog>.<schema>.<table> TO `analysts`;
```

**Step 4: Share the objects**

Give the group `CAN USE` on the warehouse and `CAN VIEW` on the dashboard, in the Share dialog of each object.

## Layer 1: Identities and account roles

Identities are the answer to "who are you". Roles say what an identity can administer.

| Identity | What it is |
|---|---|
| Users | People, identified by an email address |
| Service principals | Identities for automation, either managed by Databricks or managed by Microsoft Entra ID |
| Groups | Collections of users, service principals and other groups. Groups come from the account, from an external identity provider, from the system, or are local to a workspace (a legacy kind) |

System groups are `account users`, and in each workspace `users` and `admins`. Unity Catalog works with account groups. A group that exists only in one workspace is not a Unity Catalog principal: when we created a workspace group through the SCIM API and used it in a `GRANT`, the statement failed with `[ErrorClass=PRINCIPAL_DOES_NOT_EXIST.PRINCIPAL_DOES_NOT_EXIST] Could not find principal with name perm-test-group.`

| Role | What it can do |
|---|---|
| Account admin | Manages the account: workspaces, users, groups, the metastore. Does not get access to a workspace by default |
| Workspace admin | A member of the workspace `admins` group. Manages the workspace: users, entitlements, compute, objects. Gets data access only through Unity Catalog privileges |
| Metastore admin | An optional role for managing a metastore and its objects |
| Marketplace admin, billing admin | Specialised account roles |
| Service principal manager, service principal user | Control who can manage a service principal and who can run jobs as it |
| Group manager | Can manage the members of a group |

The documentation says: "Initially, users have no access to data in a metastore." It also says workspace admins "can create objects but cannot make grants on or change ownership of existing objects they do not own." We tested the second point (see layer 3): a workspace admin with `USE CATALOG` and `USE SCHEMA` but no `SELECT` could not read the table, and could not grant itself `SELECT`.

## Layer 2: Entitlements and admin roles

Entitlements decide what an identity can do in a workspace at all. The documentation lists five.

| Display name | API name | What it allows |
|---|---|---|
| Workspace access | `workspace-access` | Creating and using core workspace features: notebooks, jobs, models and pipelines |
| Databricks SQL access | `databricks-sql-access` | Creating and using Databricks SQL features (dashboards, queries, Genie Agents) and using SQL warehouses |
| Consumer access | `workspace-consume` | Using Genie Agents, Databricks Apps and other resources the user already has permission to, and eligibility for SQL warehouse access from BI tools. It cannot view SQL warehouses or query history, and gives no permission on data, compute or objects |
| Allow unrestricted cluster creation | `allow-cluster-create` | Creating unrestricted clusters |
| Allow pool creation | `allow-instance-pool-create` | Creating instance pools |

Defaults for a new workspace: the `admins` group always has all of them. Under the newer behavior, which the documentation gives September 14, 2026 as the date it is enforced for all workspaces, the `users` group has no entitlements, and you choose the entitlements when you add each user, group or service principal. A user needs at least one access entitlement to enter a workspace. Check the entitlements page for your workspace, because it still describes the older behavior in places.

A workspace admin has all entitlements, and still has no data access of its own. A test service principal in the `admins` group failed with `does not have USE CATALOG on Catalog` when it had no Unity Catalog privileges, with `does not have SELECT on Table` when it had `USE CATALOG` and `USE SCHEMA`, and with `PERMISSION_DENIED: Principal '<name>' does not have MANAGE on Table '<catalog>.<schema>.<table>'.` when it tried to grant itself `SELECT`.

## Layer 3: Unity Catalog privileges

Unity Catalog answers "which data can you touch". Objects are securables in a hierarchy, and privileges are granted on them.

[image: unity-catalog-hierarchy.png | Caption: The Unity Catalog securables. Catalogs and schemas hold the data objects. | Alt: A hierarchy diagram. The metastore contains storage credentials, which contain external locations, a group of connections, service credentials, shares, recipients, providers and clean rooms, and catalogs. A catalog contains schemas. A schema contains tables, views, materialized views, streaming tables and metric views, volumes, and functions and registered models.]

[ANIMATION: inheritance]

### Inheritance

"When you grant a privilege on a parent object, that privilege automatically applies to all current and future child objects." We tested it: after `GRANT SELECT ON SCHEMA`, a table created later in that schema was readable by the service principal with no new grant. Privileges granted on the metastore do not inherit, with one exception: `READ METADATA` inherits to all objects in the metastore.

To read a table you need `USE CATALOG` on its catalog, `USE SCHEMA` on its schema and `SELECT` on the table, and all three are required.

### Privileges by securable

| Securable | Privileges, as the documentation names them |
|---|---|
| Catalog | `ALL PRIVILEGES`, `APPLY TAG`, `BROWSE`, `CREATE SCHEMA`, `USE CATALOG`, `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `USE SCHEMA`, and the child privileges it passes down (for example `SELECT`, `MODIFY`, `CREATE TABLE`, `EXECUTE`, `READ VOLUME`) |
| Schema | `ALL PRIVILEGES`, `APPLY TAG`, `USE SCHEMA`, `MANAGE`, `READ METADATA`, `EXTERNAL USE SCHEMA`, `CREATE TABLE`, `CREATE VOLUME`, `CREATE FUNCTION`, `CREATE MODEL`, `CREATE MATERIALIZED VIEW`, and the child privileges |
| Table | `ALL PRIVILEGES`, `APPLY TAG`, `DELETE`, `INSERT`, `MANAGE`, `MODIFY`, `READ METADATA`, `SELECT`, `UPDATE` (`INSERT`, `UPDATE` and `DELETE` are in Beta) |
| View | `ALL PRIVILEGES`, `APPLY TAG`, `MANAGE`, `READ METADATA`, `SELECT` |
| Materialized view | `ALL PRIVILEGES`, `APPLY TAG`, `MANAGE`, `READ METADATA`, `REFRESH`, `SELECT` |
| Volume | `ALL PRIVILEGES`, `APPLY TAG`, `MANAGE`, `READ METADATA`, `READ VOLUME`, `WRITE VOLUME` |
| Function and registered model | `ALL PRIVILEGES`, `EXECUTE`, `MANAGE`, `READ METADATA`; models also `APPLY TAG` and `CREATE MODEL VERSION` |
| External location | `ALL PRIVILEGES`, `BROWSE`, `CREATE EXTERNAL TABLE`, `CREATE EXTERNAL VOLUME`, `CREATE FOREIGN SECURABLE`, `CREATE MANAGED STORAGE`, `EXTERNAL USE LOCATION`, `MANAGE`, `READ FILES`, `READ METADATA`, `WRITE FILES` |
| Storage credential | `ALL PRIVILEGES`, `CREATE EXTERNAL LOCATION`, `CREATE EXTERNAL TABLE`, `MANAGE`, `READ FILES`, `READ METADATA`, `WRITE FILES` |
| Connection | `ALL PRIVILEGES`, `CREATE FOREIGN CATALOG`, `MANAGE`, `READ METADATA`, `USE CONNECTION` |
| Share | `SELECT`, granted to a recipient |
| Metastore | `CREATE CATALOG`, `CREATE CONNECTION`, `CREATE EXTERNAL LOCATION`, `CREATE SHARE`, `CREATE STORAGE CREDENTIAL`, `CREATE RECIPIENT`, `CREATE PROVIDER`, `USE SHARE`, `MANAGE ALLOWLIST`, and others |

For a metric view, a view and a materialized view, you grant `SELECT` on the view itself. A reader needs `SELECT` on the view, `USE CATALOG` and `USE SCHEMA`. On SQL warehouses, standard compute and dedicated compute on Databricks Runtime 15.4 and above, Unity Catalog checks the view owner's permissions on the underlying data, so the owner must keep `SELECT` on the sources.

### Ownership, ALL PRIVILEGES, MANAGE and BROWSE

- Every securable has an owner: a user, a service principal or a group. The principal that creates an object becomes its owner. Ownership does not inherit downward. An owner gets the capabilities of `ALL PRIVILEGES` without an explicit grant, and `SHOW GRANTS` does not list them: for a table we made a service principal the owner of, `SHOW GRANTS` returned nothing.
- An owner still needs the usage privileges. The service principal that owned the table failed with `does not have USE CATALOG on Catalog` until it had `USE CATALOG` and `USE SCHEMA`. With those two only, it could `SELECT` and `INSERT` on its own table and could not read another table.
- `ALL PRIVILEGES` excludes `EXTERNAL USE SCHEMA`, `EXTERNAL USE LOCATION`, `MANAGE` and `READ METADATA`.
- `MANAGE` lets you grant privileges on an object and manage it, and it does not grant data access by itself. Users with `MANAGE` "can explicitly grant themselves these privileges".
- `BROWSE` lets you see that an object exists and read its basic metadata, with no data access. It needs a request that asks for it: in the REST API, listing tables as a principal with only `BROWSE` failed with HTTP 403 `does not have USE CATALOG` until the request used `include_browse=true`. Then it returned the table names and a table's 3 columns, marked `browse_only: true`. A query for the data failed with `does not have SELECT on Table`.

### Workspace bindings

A catalog, a storage credential or an external location can be bound to specific workspaces. The default is open: accessible from all workspaces in the metastore. A catalog can also be bound read-only. A metastore admin, the owner or a principal with `MANAGE` sets the bindings.

### Row filters, column masks and ABAC

Row filters and column masks restrict rows and values for a table and add restrictions only; they grant no access. We set both on a copy of the table. A service principal with `SELECT` only saw the 2 rows of the filter (region North) with the `amount` column NULL. The owner saw the same 2 rows with the amounts visible: the filter applies to the owner too, and the mask function decides who sees values. You cannot apply them to a view. Attribute-based access control (ABAC) policies are created with `CREATE POLICY`, need `MANAGE` or ownership at the level where you attach them, and need governed tags. Policies on tables have no status label in the documentation. Policies on views are in Beta. You cannot apply ABAC policies to metric views, and a metric view cannot be materialized if the view or a source uses row filters, column masks or ABAC.

## Layer 4: Workspace object permissions

Workspace objects have access control lists. Each object type has its own permission levels, listed lowest to highest.

| Object | Permission levels, lowest to highest, as the documentation lists them |
|---|---|
| Jobs | `NO PERMISSIONS`, `CAN VIEW`, `CAN MANAGE RUN`, `CAN EDIT` (Beta, only for jobs in workspace folders), `IS OWNER`, `CAN MANAGE` |
| Lakeflow pipelines | `NO PERMISSIONS`, `CAN VIEW`, `CAN RUN`, `CAN EDIT` (Beta, only for pipelines in workspace folders), `CAN MANAGE`, `IS OWNER` |
| Compute (clusters) | `NO PERMISSIONS`, `CAN VIEW` (Beta), `CAN ATTACH TO`, `CAN RESTART`, `CAN MANAGE` |
| SQL warehouses | `NO PERMISSIONS`, `CAN VIEW`, `CAN MONITOR`, `CAN USE`, `IS OWNER`, `CAN MANAGE` |
| Notebooks and files | `NO PERMISSIONS`, `CAN VIEW`, `CAN RUN`, `CAN EDIT`, `CAN MANAGE` |
| Folders | `NO PERMISSIONS`, `CAN VIEW`, `CAN EDIT`, `CAN RUN`, `CAN MANAGE` |
| Dashboards | `NO PERMISSIONS`, `CAN VIEW` (the API calls it `CAN READ`), `CAN RUN`, `CAN EDIT`, `CAN MANAGE` |
| Genie Agents | `NO PERMISSIONS`, `CAN VIEW`, `CAN RUN`, `CAN EDIT`, `CAN MANAGE` (`CAN VIEW` and `CAN RUN` grant the same abilities) |
| Alerts | `NO PERMISSIONS`, `CAN RUN`, `CAN MANAGE` |
| Queries | `NO PERMISSIONS`, `CAN VIEW`, `CAN RUN`, `CAN EDIT`, `CAN MANAGE` |
| Secret scopes | `READ`, `WRITE`, `MANAGE` |

Pipelines list `IS OWNER` after `CAN MANAGE`, while jobs and SQL warehouses list it before. The documentation shows the same abilities for `IS OWNER` and `CAN MANAGE` in the jobs table, and a job has only one owner.

[image: workspace-permissions-cheat-sheet.png | Caption: Permission levels for workspace objects, lowest to highest, as the documentation lists them. | Alt: A table with one row for each object type and its permission levels in order. For example, jobs go from no permissions through can view, can manage run, can edit, is owner and can manage, and SQL warehouses go from no permissions through can view, can monitor, can use and is owner to can manage.]

- Admins and the creator of an object get `CAN MANAGE`. The creator of a job gets `IS OWNER`.
- Folders pass permissions to the objects in them for dashboards, alerts and Genie Agents. For jobs and pipelines in folders it is Beta.
- Only a workspace admin can change the owner of a job, a dashboard, a query or an alert.
- Databricks Apps permissions are on their own page. Secret scopes use `READ`, `WRITE` and `MANAGE`.

We tested one level. A service principal with `CAN VIEW` on a job could read its settings, and `POST /api/2.2/jobs/run-now` returned HTTP 403 `User <id> does not have Manage Run or Owner or Admin permissions on job <id>`. `CAN VIEW` shows a job. It does not run it.

## Where the layers meet

### A job runs as an identity, not as the person who starts it

A job has two sets of permissions: job permissions that decide who can view, run and manage it, and the run as identity that decides what it can read. If person A creates a job, person B is set as run as, and person C starts it, the job runs with person B's privileges. The creator is the run as identity by default.

We tested it. A service principal created a notebook job that reads a table, so the job runs as that principal. The person starting the job could read the table directly. Run as a principal with `USE CATALOG` and `USE SCHEMA` but no `SELECT`, the run failed: `[INSUFFICIENT_PERMISSIONS] Insufficient privileges: Principal '<service principal>' does not have SELECT on Table '<catalog>.<schema>.<table>'. SQLSTATE: 42501`. After `SELECT` was granted to the run as principal, the next run succeeded. Grant data privileges to the identity that runs the job.

To change run as, you need `CAN MANAGE` or `IS OWNER` on the job, and the service principal user role on the service principal. A group can be the run as identity only if it is an account group assigned to the workspace. Someone who edits a job's tasks changes the code that runs with the run as identity's privileges.

### Dashboards: whose data permissions?

A published dashboard has two credential options. With Share data permissions (the default), viewers run queries with the publisher's data permissions, which "might expose data to users who have not been granted direct access to it". With Individual data permissions, viewers run queries with their own credentials and need access to the data. Compute access always comes from the publisher's credentials. Row filters and column masks are enforced per viewer only with individual data permissions. We could not test what a viewer without table access sees, because it needs a second person to open a published dashboard.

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
