# Permissions fact sheet

Fetched 2026-12-03 from learn.microsoft.com (Azure Databricks docs). Every row has its page URL. Parts: 1 identities, roles and entitlements; 2 Unity Catalog privileges; 3 workspace bindings, row filters, masks, ABAC and workspace object permissions, run-as and credentials.

---

# Facts 1: identities, roles, entitlements, restricting settings

Source: official Azure Databricks docs on learn.microsoft.com, fetched 2026-12-03. Base: https://learn.microsoft.com/en-us/azure/databricks
Short names for URLs: IDENT = /admin/users-groups/ ; USERS = /admin/users-groups/users ; GROUPS = /admin/users-groups/groups ; MGROUPS = /admin/users-groups/manage-groups ; SP = /admin/users-groups/service-principals ; SPACL = /security/auth/access-control/service-principal-acl ; AIM = /admin/users-groups/automatic-identity-management ; WLG = /admin/users-groups/workspace-local-groups ; ADMC = /admin/admin-concepts ; UCADM = /data-governance/unity-catalog/manage-privileges/admin-privileges ; ENT = /security/auth/entitlements ; MIG = /security/auth/system-group-entitlements-migration ; CONS = /ai-bi/consumers/ ; PERMC = /data-governance/unity-catalog/access-control/permissions-concepts ; RWA = /admin/workspace-settings/restrict-workspace-admins

## A. Identities

| Item | What the docs say | URL |
|---|---|---|
| Identity types | "Databricks supports three types of identities": Users (email addresses), Service principals (jobs, automation, CI/CD), Groups ("All Databricks identities can be assigned as members of groups") | IDENT |
| Account vs workspace | Identity federation: manage identities centrally at account level, assign to workspaces. "All new workspaces are enabled for identity federation by default" and it "cannot [be] disable[d]". Legacy non-federated workspaces manage identities inside the workspace; users and SPs added there are auto-added to the account, groups added there are workspace-local and "not added to the account" | IDENT |
| Account level role | "Users in a Azure Databricks account do not have any default access to a workspace, data, or compute resources." Account-only users are like view-only (can view objects shared with them) | IDENT, USERS |
| Adding to workspace | Account admin or workspace admin assigns identity to workspace. Workspace admin adding a new identity directly "automatically adds the identity to the account and assigns it to that workspace" | IDENT |
| Limits | Default 10,000 users+SPs and 5,000 groups per account; accounts created on/after 2025-11-17: 50,000 and 10,000; per workspace 10,000 users+SPs, 5,000 groups. A user cannot belong to more than 50 accounts | IDENT, USERS |
| Sync from Entra ID | Automatic identity management (AIM) recommended, default on for accounts created after 2025-08-01; Entra ID is source of record. SCIM connector also possible. SCIM "does not support nested groups" and "does not support syncing service principals" | IDENT, GROUPS, SP, AIM |
| JIT / SSO | Entra ID SSO on by default; JIT provisioning always on when AIM is on | IDENT, AIM |
| Who manages identities | Account admins (add/update/delete users, SPs, groups; assign admin roles; auto Manage on all groups and SP manager on all SPs). Workspace admins (add to account; "Cannot update or delete users or service principals in the account"; grant workspace access; manage legacy workspace-local groups; Manage on groups they create, SP manager on SPs they create). Group managers, Service principal managers | IDENT |
| Deactivate / delete | Account admins delete users from account, workspace admins cannot. Deactivation only via SCIM API (not UI). Removed user keeps permissions 90 days | USERS |

### Group sources (exact "Source" column values)

| Source | What it is | URL |
|---|---|---|
| Account | Can be granted UC data access, roles on SPs and groups, workspace permissions and workspace object permissions. "Members inherit workspace object permissions from all account groups of which they are a member, regardless of whether the group is assigned to the workspace." | GROUPS |
| External | Created from IdP (Entra ID), kept in sync, "also considered account groups". Membership not editable in account console by default (Immutable external groups preview); AIM-managed external groups cannot be updated in Databricks at all | GROUPS, MGROUPS |
| System | Account has `account users` (all users and SPs). Each workspace has `users` and `admins`. "System groups cannot be deleted or have their entitlement grants modified." | GROUPS |
| Workspace | Workspace-local, legacy. "cannot be assigned to other workspaces, granted access to Unity Catalog data, or assigned account-level roles". In federated workspaces manageable only via Workspace Groups API | GROUPS, WLG |

### Nesting

| Fact | Quote or detail | URL |
|---|---|---|
| AIM supports nested groups | "Automatic identity management supports nested groups." Members of nested groups inherit permissions from provisioned groups; adding Group-P to a workspace gives access to members of nested Group-C. Only first nesting level shown on group detail page | GROUPS, AIM |
| SCIM does not | "SCIM provisioning does not support nested groups" | GROUPS, /admin/users-groups/scim/aad |
| Restrictions | "You cannot add workspace-local groups or system groups as members of account groups." Group can be a member of `admins` only if directly assigned to workspace and workspace is federated. Groups indirectly assigned (through a parent group) cannot be removed from the workspace directly | MGROUPS |
| Users/admins nesting after migration | "You can't nest the users and admins groups as members of other groups." | MIG |
| Disabling AIM | "No permission inheritance: Users managed by automatic identity management cannot inherit permissions from parent groups." | AIM |
| API visibility | Nested groups not directly provisioned to account are visible in UI but not retrievable via APIs or Terraform. Direct-member API does not expand nested groups; Transitive Parent Group API lists all | AIM |

### Service principals

| Type | What the docs say | URL |
|---|---|---|
| Azure Databricks managed SP | Managed in Databricks; authenticates with Databricks OAuth and personal access tokens. Recommended for Databricks automation | SP |
| Microsoft Entra ID managed SP | Managed in Entra ID (needs Entra application, extra permissions); authenticates with Databricks OAuth and Entra ID tokens. Recommended "in cases where you must authenticate with Azure Databricks and other Azure resources at the same time" | SP |
| System / application SPs | Created and managed by Databricks for internal services (predictive optimization, scheduled dashboard refresh); cannot be created, modified or impersonated | SP |
| API-only | SPs give "API-only access" | SP |

## B. Roles

| Exact name | What it can do | What it cannot do / notes | URL |
|---|---|---|---|
| Account admin | Whole account: create/link metastores, create workspaces, assign account admin and workspace admin roles (any user, any workspace), assign optional metastore admin, grant privileges on metastores, enable OpenSharing, storage credentials, enable system tables, manage identities, account settings, previews | "Other account admins do not have access to the workspace by default, but they can grant themselves or any user the workspace admin role." The account admin who creates a workspace is automatically a workspace admin there. First account admin must be set by an Entra ID Global Administrator | ADMC, UCADM |
| Workspace admin (member of `admins` system group; UI toggle "Admin access") | Single workspace: manage workspace identities/membership, assign workspace admin, job ownership and Run as, compute and cluster policies, workspace settings, ACLs: "Workspace admins have the CAN MANAGE permission on all objects in their workspace". In metastores enabled for UC automatically (workspaces created after 2023-11-09) holds default privileges CREATE CATALOG, CREATE CLEAN ROOM, CREATE EXTERNAL LOCATION, CREATE SERVICE CREDENTIAL, CREATE STORAGE CREDENTIAL, CREATE CONNECTION, CREATE SHARE, CREATE RECIPIENT, CREATE PROVIDER (granted to system group `_workspace_admins_<workspace_name>_<workspace_id>`; if revoked, cannot be re-granted to that group). Default owner of the workspace catalog | "Workspace admins can create objects but cannot make grants on or change ownership of existing objects they do not own." Cannot update/delete account users or SPs. Can be restricted by RestrictWorkspaceAdmins. Azure Contributor/Owner become workspace admin on Launch Workspace | ADMC, UCADM, USERS, /security/auth/access-control/ |
| Metastore admin (optional) | Default privileges on metastore: CREATE CATALOG, CREATE CLEAN ROOM, CREATE CONNECTION, CREATE EXTERNAL LOCATION, CREATE SERVICE CREDENTIAL, CREATE STORAGE CREDENTIAL, CREATE FOREIGN CATALOG, CREATE SHARE, CREATE RECIPIENT, CREATE PROVIDER, CREATE MATERIALIZED VIEW, MANAGE ALLOWLIST. As metastore owner: manage privileges and transfer ownership of any object in metastore, read/update metadata, set tags, delete metastore. Only role that can change ownership of or grant on objects it does not own (e.g. taking over a catalog) | "There is no direct access by default." Data access is indirect because it can transfer ownership to itself; "Permission grants are audit-logged." Scope: one metastore (one per region). Assigned by account admin (Catalog > metastore > Metastore Admin > Edit); groups recommended. Initial metastore admin = account admin who creates it manually; auto-provisioned metastores have none. Takes up to 30 s to apply | UCADM |
| Marketplace admin | "Manage their account's Databricks Marketplace provider profile, including creating and managing Marketplace listings." Required to access the Provider console. Granted in account console user page, Roles tab, "Marketplace admin" | Cannot be assigned to groups in the account console; use Account Access Control API role id `roles/marketplace.admin` | ADMC, /marketplace/get-started-provider, MGROUPS |
| Billing admin (also listed) | "View budgets and manage the serverless usage policies across account." API id `roles/billing.admin` | Not assignable to groups in console | ADMC, MGROUPS |
| Service Principal Manager (UI: "Service principal: Manager") | "allows you to manage roles on a service principal." Account-level role, defined once, applies across workspaces. Creator gets it automatically; account admins have it on all SPs; workspace admins on SPs they create | "Users with the Service Principal Manager role do not inherit the Service Principal User role" (must assign it explicitly to run jobs). SPs created before 2023-06-13: creator does not get it by default | SP, SPACL |
| Service Principal User (UI: "Service principal: User") | "allows workspace users to run jobs as the service principal. The job will run with the identity of the service principal, instead of the identity of the job owner." | Do not grant to the workspace `users` group (every member, including consumer-only users, could run jobs as the SP). Workspace admin can set job Run as to any SP on which they have this role | SP, SPACL, CONS |
| Group manager (permission "Manage" on a group) | Manage membership, delete groups, grant Manage and Assume on the group | Account admins have it on all groups; workspace admins on groups they create. "Assume" permission (API role `roles/group.assumer`) is the basis of RBAC | MGROUPS, GROUPS |

### Workspace admin and data access (quotes)

| Quote | URL |
|---|---|
| "Initially, users have no access to data in a metastore. Azure Databricks account admins, workspace admins, and metastore admins have default privileges for managing Unity Catalog." | /data-governance/unity-catalog/manage-privileges/ |
| "Workspace admins can create objects but cannot make grants on or change ownership of existing objects they do not own." | UCADM |
| Workspace admins are default owners of the workspace catalog; ownership allows them "to grant themselves read and write access to all data in the catalog (no direct access by default; granting permissions is audit-logged)." | UCADM |
| "Users in a Azure Databricks account do not have any default access to a workspace, data, or compute resources." | IDENT |
| "Other account admins do not have access to the workspace by default" | ADMC |
| Metastore admin: "There is no direct access by default. Permission grants are audit-logged." | UCADM |

### Who can create catalogs and default owner

| Fact | Quote | URL |
|---|---|---|
| Requirement | "You must have the CREATE CATALOG privilege on the metastore." (Runtime 11.3+ with UC-compliant access mode; SQL warehouses always supported) | /catalogs/create-catalog |
| Holders by default | Metastore admins; workspace admins (workspaces created after 2023-11-09 with automatic UC enablement) via the `_workspace_admins_...` system group. Account admins create metastores, not catalogs by default | UCADM |
| Default owner | "The principal that creates an object becomes its initial owner." Owner can be user, SP or group. Workspace admins are the default owners of the workspace catalog | PERMC, UCADM |
| Ownership semantics | Owner has all capabilities implicitly (ALL PRIVILEGES not shown in SHOW GRANTS), can manage all child objects, ownership does not inherit downward | PERMC |
| Workspace catalog | All workspace users get USE CATALOG, and USE SCHEMA, CREATE TABLE, CREATE VOLUME, CREATE MODEL, CREATE FUNCTION, CREATE MATERIALIZED VIEW on the `default` schema. Not maintained across workspaces if the catalog is bound to another workspace | UCADM |

## C. Entitlements

Intro quote: "An entitlement is a property that allows a user, service principal, or group to interact with Azure Databricks in a specified way. Entitlements are assigned to users at the workspace level. Entitlements are available only in the Premium plan." "To access a Azure Databricks workspace, a user must have at least one access entitlement." (ENT)

| Display name (UI) | API / SCIM name | What it allows | URL |
|---|---|---|---|
| Consumer access | `workspace-consume` | Genie One (workspace level), Lakeflow Designer, Genie Agents, Databricks Apps and other resources the user already has permission to; query Unity Gateway services (models, MCP, skills) via CLI `ug` or REST; eligibility for SQL warehouse access from BI tools (cannot view SQL warehouses or Query History). Grants no additional permissions on objects, compute or data. Beta for workspace resources | ENT, CONS |
| Databricks SQL access | `databricks-sql-access` | Create and use Databricks SQL features: dashboards, queries, Genie Agents; use SQL warehouses; read/write Databricks SQL objects | ENT |
| Workspace access | `workspace-access` | Create and use core workspace features: notebooks, jobs, models, pipelines (Data Science & Engineering objects). Needed for Genie Agent calling a UC function over an HTTP connection or `vector_search()`, and for draft-dashboard Lakeview API endpoints (users with only SQL access get 403) | ENT |
| Allow unrestricted cluster creation | `allow-cluster-create` | Create unrestricted clusters. Workspace admins always have it, cannot be removed | ENT |
| Allow pool creation | `allow-instance-pool-create` | Instance pool creation. Admins always have it, cannot be removed | ENT |
| Admin access (UI toggle, not in the API entitlement table) | not listed | Under Entitlements on a user page, turn on "Admin access" to assign the workspace admin role | USERS |

Capability matrix from ENT: Read/run shared dashboards, Genie Agents, Apps: all three. Lakeflow Designer: Consumer + Workspace access. Unity Gateway list/query: Consumer + Workspace access. Query SQL warehouses via BI tools: Consumer + SQL access. Read/write Databricks SQL objects: SQL access only. Read/write Data Science & Engineering objects: Workspace access only. Read/write workspace resources through consumer experiences: Consumer + Workspace access.

### Consumer access and SQL access relation

| Fact | Quote | URL |
|---|---|---|
| Additive | "entitlements are additive, users with additional workspace entitlements can use both the simplified consumer experience and standard workspace interfaces" | CONS |
| Legacy inheritance | "Until your workspace migrates to the new entitlement behavior, users with consumer access also inherit all entitlements granted to the users system group." Consumer-only experience needs entitlements assigned individually, not via `users` | CONS, ENT |
| Both give BI tool SQL warehouse querying | Matrix row: Consumer access and Databricks SQL access both tick "Query SQL warehouses using BI tools" | ENT |
| Both read shared Genie Agents/dashboards | Matrix row shared by all three | ENT |

### Defaults

| Principal | Default | URL |
|---|---|---|
| `admins` group / workspace admins | Always Workspace access, Allow unrestricted cluster creation, Allow pool creation (cannot be removed). Databricks SQL access by default "but it can be removed. However, because admins retain entitlement management permissions, they can reassign it". New behavior: `admins` has all workspace entitlements, locked | ENT, MIG |
| `users` group, legacy behavior | "Workspace users are granted Workspace access and Databricks SQL access by default through their membership in the users group. All workspace users and service principals are automatically added to this group." No cluster/pool creation for non-admins unless explicitly assigned | ENT |
| `users` group, new behavior | "The users group has no entitlements"; "You select each principal's entitlements when you add them"; new principals do not inherit from `users`. Existing `users` entitlements moved to workspace-local clone group `users-clone-<TIMESTAMP>` (name editable). Cannot nest users/admins | MIG, GROUPS, ENT |
| API / Terraform add without entitlements, new behavior | "to maintain backward compatibility, the principal is granted the entitlements that were previously granted to the workspace users group" | MIG |
| Timeline | Opt-in 2026-06-15; auto-enabled 2026-07-27 for workspaces not opted in/out; enforced for all workspaces 2026-09-14. Not applied to Azure Government. Workspace setting: Settings > Advanced > Access control > "New behavior: Choose entitlements when adding principals to workspaces" (shows "Legacy behavior (action might be needed)" before migration) | MIG, /release-notes/whats-coming |
| New group created in UI | Entitlements chosen when creating ("Enter a name for the group and select entitlements") | MGROUPS |

### How granted

| Route | Detail | URL |
|---|---|---|
| Workspace admin settings | Settings > Identity and access > Manage next to Users / Service principals / Groups > select principal > toggle entitlement. Inherited-from-group toggles show selected but greyed; remove via group membership or group entitlement | ENT |
| Account console | Workspaces > workspace > Permissions tab > Add permissions > select user/SP/group, "assign workspace entitlements", Save | USERS, MGROUPS |
| API | Workspace Users, Service Principals, Groups SCIM APIs, e.g. PATCH `/api/2.0/preview/scim/v2/Groups/<id>` with op `add`, path `entitlements`, value `{"value":"allow-instance-pool-create"}`. Workspace assignment APIs (permissionassignments) recommended for specifying entitlements at assignment | ENT, USERS, MIG |
| Principals | Users, service principals and groups all supported. Members get group entitlements; removing group entitlement affects all members not otherwise entitled | ENT |

## D. Settings that restrict behaviour (mention in a permission walk-through)

| Setting | Effect | Default | URL |
|---|---|---|---|
| RestrictWorkspaceAdmins `status` (`ALLOW_ALL` / `RESTRICT_TOKENS_AND_JOB_RUN_AS`) | Account admin only. When restricted, workspace admins can only change job, query, legacy alert owner to themselves; Run as only themselves or SPs where they hold Service Principal User. When ALLOW_ALL workspace admins can create tokens for any SP in workspace | ALLOW_ALL | RWA, SP |
| RestrictWorkspaceAdmins `disable_gov_tag_creation` | Stops workspace admins creating governed tags unless an account admin grants CREATE; per workspace; API/CLI only | false (admins can create) | RWA |
| New entitlement behavior setting | See C; changes what `users` grants | Enforced from 2026-09-14 | MIG |
| RBAC / enforced role assumption | Users must assume a role (a group with Assume permission) to enter workspace; premium only for workspace admin RBAC. A user with no assignment can still enter by assuming a role assigned to the workspace. Role session replaces user-identity permissions | Off until enabled (Enable RBAC) | /security/auth/rbac/, /security/auth/rbac/enforce-role-assumption, ADMC |
| Workspace-catalog binding | Limits catalog access by workspace boundary, even for workspace admins and users; catalogs shared with all attached workspaces unless bound | All workspaces attached to metastore | /data-governance/unity-catalog/create-catalogs |
| Personal access token authentication | Workspace setting; when disabled tokens cannot authenticate and none can be created; PAT permissions can be set per user/group. Max token lifetime 730 days | Enabled | /admin/access-control/tokens |
| Account access denylist (with AIM) | Account admins block identities; transitive through nested groups | none | AIM |
| Immutable external groups preview | Blocks editing external group membership in account console | on by default per page text | MGROUPS |
| Workspace visibility control | If disabled, every workspace user (including consumer-only) sees names of notebooks, files, folders they cannot open | not stated | CONS |
| Shared folder | Every workspace user and SP has full permissions on Shared, including consumer-only | n/a | CONS |
| Metastore admin assignment | Needed to change ownership of objects you do not own, or remove default workspace admin permissions | optional | UCADM |
| Account-level limits and deactivation | See A | n/a | IDENT, USERS |

## Open questions (NOT FOUND)

- No page found with a sentence that literally says "workspace admins do not automatically have access to data". Closest quotes are in the section above (no initial access; cannot grant on objects they do not own; no direct access by default for owners of the workspace catalog).
- No entitlement beyond the five API names (`workspace-consume`, `workspace-access`, `databricks-sql-access`, `allow-cluster-create`, `allow-instance-pool-create`) is listed in ENT. No separate Genie or AI-feature entitlement found; Genie Agents, Genie One, Lakeflow Designer, Unity Gateway are governed by the existing three access entitlements.
- No page found listing SCIM display strings for entitlements other than the table in ENT (ENT gives "Entitlement name" and "Entitlement API name" only; the exact UI toggle label for Allow pool creation and Allow unrestricted cluster creation are as shown in ENT).
- Exact default of "Immutable external groups preview" not stated explicitly beyond "by default" behaviour.
- Pages for /admin/users-groups/entitlements, /admin/access-control/entitlements and a workspace visibility control page returned 404; the entitlements page lives at /security/auth/entitlements.
- Default owner of a catalog created by an admin on behalf of others: only "the principal that creates an object becomes its initial owner" found; no catalog-specific page text.

## Disagreements

| Topic | Page A | Page B |
|---|---|---|
| Default entitlements of the `users` group | ENT "Default entitlements" says users get Workspace access and Databricks SQL access by default via `users` (legacy text, same page also carries the June 2026 note) | GROUPS, MIG say that after the change `users` has no entitlements and admins has all; enforced 2026-09-14 (already past on 2026-12-03). /release-notes/whats-coming still heads this "Upcoming behavior change" |
| Current-tense vs future-tense | CONS: "Until your workspace migrates..." and "This change is enforced for all workspaces on September 14, 2026" (written as future) | MIG lists the Sep 14 2026 enforcement in a timeline; the live UI setting may show either state. Verify in the target workspace Settings > Advanced > Access control |
| Whether workspace admins hold Databricks SQL access | ENT: admins "also granted Databricks SQL access by default, but it can be removed" | MIG/GROUPS: `admins` has "all workspace entitlements" and they are locked (cannot be removed) |
| Workspace-level permissions inheritance from account groups | GROUPS: members inherit workspace object permissions from all account groups regardless of assignment (stated as current) | /security/auth/access-control/ and /admin/users-groups/best-practices: "In an upcoming release, account group membership also affects workspace object permissions" (stated as future) |

All URLs are under https://learn.microsoft.com/en-us/azure/databricks followed by the path shown.

---

# Facts 2: Unity Catalog privileges, securables, ownership

Fetched 2026-12-03 from learn.microsoft.com (base https://learn.microsoft.com/en-us/azure/databricks). Quotes are verbatim from the pages. No blogs, no sign-in.

Sources (U = path under base):
- P1 privileges reference (page "Unity Catalog privileges reference", last updated 2026-11-26): /data-governance/unity-catalog/access-control/privileges-reference . The older path /data-governance/unity-catalog/manage-privileges/privileges returns the identical page.
- P2 securable objects reference (updated 2026-11-26): /data-governance/unity-catalog/securable-objects
- P3 permissions model concepts (updated 2026-11-09): /data-governance/unity-catalog/access-control/permissions-concepts
- P4 manage privileges (grant, revoke, show, ownership; updated 2026-12-01): /data-governance/unity-catalog/manage-privileges/
- P5 GRANT / SHOW GRANTS / REVOKE / privileges syntax: /sql/language-manual/security-grant , /security-show-grant , /security-revoke , /sql/language-manual/sql-ref-privileges
- P6 views: /views/ ; ALTER VIEW: /sql/language-manual/sql-ref-syntax-ddl-alter-view
- P7 standalone materialized views: /ldp/dbsql/materialized ; ALTER MATERIALIZED VIEW: /sql/language-manual/sql-ref-syntax-ddl-alter-materialized-view
- P8 CREATE STREAMING TABLE: /sql/language-manual/sql-ref-syntax-ddl-create-streaming-table ; ALTER STREAMING TABLE: /sql/language-manual/sql-ref-syntax-ddl-alter-streaming-table
- P9 metric views: /metric-views/create/sql , /metric-views/materialization , /metric-views/ , ALTER VIEW (P6)
- P10 admin roles: /data-governance/unity-catalog/manage-privileges/admin-privileges

## 1. Securable hierarchy (P2, P1, P3)

"Securable objects in Unity Catalog are hierarchical ... The metastore is the top-level securable object. Within this metastore, your data assets live in a three-level namespace that defines its catalog, schema, and type of asset, such as table (catalog.schema.table)." (P2)

Container objects: only catalogs and schemas. "Non-container objects, like tables, views, volumes, and functions, don't contain child objects." (P3)

| Level | Securable types (as P2 lists them) |
|---|---|
| Top | Metastore ("scoped to a single cloud region") |
| Under metastore | Catalog |
| Under catalog | Schema |
| Under schema (data and AI assets) | Table (managed, external, foreign), View, Materialized view, Metric view, Flow (Beta), Volume (managed, external), Function (UDFs, stored procedures, registered models), Model (registered model, container of versions), Service (Beta: model, model provider, MCP, agent services), Secret, Feature |
| Directly under metastore: external access group | Storage credential, External location, External metadata, Service credential, Connection |
| Directly under metastore: sharing group | Share, Provider, Recipient, Clean room |

Notes:
- Streaming tables: not a separate section on P2 or in the P1 privilege table. P8 treats them with TABLE privileges (SELECT, MANAGE, owner). See section 7.
- Foreign catalogs: P1 only mentions "foreign catalogs" via CREATE FOREIGN CATALOG on a CONNECTION and "Foreign tables are tables from a foreign catalog" (P2). No separate foreign catalog securable or privilege table row. Treated as a catalog.
- Model versions: not a separate securable in P1/P2. "A model is a container that can hold multiple versions." APPLY TAG on a registered model also enables version tagging; EXECUTE gives metadata for all versions.
- Registered models: "Registered models are a type of function." (P1, P4)
- P1 privilege table also has securable rows Secret, Feature, Flow, External metadata, Service, Function, Model, Clean room.
- Governed tags, "credentials" as a generic object, pipelines, business semantics objects: NOT listed as securables on P1/P2. See Open questions.
- Workspace-catalog binding: "Workspace binding supersedes individual privilege grants." (P2, Catalog)
- Privilege model: "This page refers to the Unity Catalog privileges and inheritance model in Privilege Model version 1.0." Metastores created before 2022-08-25 may lack inheritance.

## 2. Privileges per securable (P1 table "What privileges apply to each securable object?")

Inheritance column: Y = granting on catalog or schema applies to current and future children (P1 per-privilege text), N = not inherited, "n/a" = not applicable.

### Metastore
Grant syntax: `GRANT <privilege> ON METASTORE TO <principal>` (no name). Account admins or metastore admins grant.

| Privilege | What it allows | Inherits down | Notes |
|---|---|---|---|
| CREATE CATALOG | Create a catalog in the metastore | N | To create a foreign catalog also needs CREATE FOREIGN CATALOG on the connection or metastore |
| CREATE CLEAN ROOM | Create a clean room | N | |
| CREATE CONNECTION | Create a connection to an external database (Lakehouse Federation) | N | With a service credential, needed on both metastore and service credential |
| CREATE EXTERNAL LOCATION | Create an external location | N | "Required on both the metastore and the storage credential." |
| CREATE EXTERNAL METADATA | Create external metadata objects (custom lineage) | N | |
| CREATE PROVIDER | Create an OpenSharing provider | N | |
| CREATE RECIPIENT | Create an OpenSharing recipient | N | |
| CREATE SHARE | Create a share | N | |
| CREATE SERVICE CREDENTIAL | Create a service credential | N | |
| CREATE STORAGE CREDENTIAL | Create a storage credential | N | |
| MANAGE ALLOWLIST | Edit allowlist of init scripts, JARs, Maven coordinates (standard access mode); "By default, the allowlist is empty." | N | Recommend metastore admins and trusted platform admins only |
| READ METADATA | View all owner-visible metadata | Y (exception) | "Unlike other metastore-level privileges, READ METADATA granted on the metastore also inherits down to all objects in the metastore." No USE CATALOG/USE SCHEMA needed |
| SET SHARE PERMISSION | Provider user sets permissions on a share, grants recipient access | N | Also needs USE SHARE and (USE RECIPIENT or recipient ownership). "Only a metastore admin can transfer ownership of a share." |
| USE MARKETPLACE ASSETS | Get or request Marketplace data products; access the read-only catalog created from a shared data product | N | "Enabled by default for all Unity Catalog metastores." |
| USE PROVIDER | View providers and shares (read-only) | N | With CREATE CATALOG, mount a share as a catalog without being metastore admin |
| USE RECIPIENT | View recipients (read-only) | N | |
| USE SHARE | View shares and their assets (read-only) | N | |

### Catalog
P1 lists: ALL PRIVILEGES, APPLY TAG, BROWSE, CREATE SCHEMA, USE CATALOG (catalog-level), plus "privileges [that] apply to securable objects in a catalog. You can grant these privileges at the catalog level to apply them to current and future objects in the catalog": CREATE FEATURE, CREATE FLOW, CREATE FUNCTION, CREATE SECRET, CREATE TABLE, CREATE MATERIALIZED VIEW, CREATE MODEL, CREATE SERVICE, CREATE VOLUME, DELETE, EXTERNAL USE SCHEMA, INSERT, READ FEATURE, READ FLOW, READ METADATA, READ SECRET, READ VOLUME, REFRESH, REFRESH FLOW, UPDATE, WRITE FLOW, WRITE SECRET, WRITE VOLUME, EXECUTE, MANAGE, MODIFY, SELECT, USE SCHEMA.
"All users have USE CATALOG on the main catalog by default."

| Privilege | What it allows | Inherits down | Notes |
|---|---|---|---|
| USE CATALOG | "Required to interact with any object inside a catalog. Does not itself grant access to data." | Not itself inherited; it is the parent requirement | Not needed if user has BROWSE for metadata discovery. MANAGE on a catalog needs no usage privilege |
| BROWSE | Discover objects, see name, description, tags, request access, without USE CATALOG/USE SCHEMA | Applies to all objects in catalog (does not show as inherited privilege in Catalog Explorer) | Catalog level only for data objects |
| CREATE SCHEMA | Create a schema in the catalog | N | Needs USE CATALOG too |
| APPLY TAG | Add and edit tags | Y | Needs USE CATALOG, USE SCHEMA. Governed tags also need ASSIGN on the governed tag |
| USE SCHEMA | Usage on schemas | Y: "you can grant USE SCHEMA on a catalog to automatically grant USE SCHEMA on all current and future schemas in the catalog" | |
| MANAGE | Manage privileges, transfer ownership, drop | Y: "granting MANAGE on a catalog also explicitly grants MANAGE on all child schemas and tables" | Not in ALL PRIVILEGES |
| READ METADATA | Full metadata visibility | Y | No usage privileges needed on a catalog |
| EXTERNAL USE SCHEMA | Temporary credential for external engines | Listed at catalog level in P1 table | "Only the catalog owner can grant this privilege." Not in ALL PRIVILEGES |
| All child-object privileges (CREATE TABLE, CREATE VOLUME, CREATE FUNCTION, CREATE MODEL, CREATE MATERIALIZED VIEW, CREATE FEATURE, CREATE FLOW, CREATE SECRET, CREATE SERVICE, SELECT, MODIFY, INSERT, UPDATE, DELETE, EXECUTE, READ VOLUME, WRITE VOLUME, REFRESH, READ FEATURE, READ SECRET, WRITE SECRET, READ FLOW, REFRESH FLOW, WRITE FLOW) | See schema and object rows | Y, "current and future objects" | |
| ALL PRIVILEGES | All catalog-level privileges | | Excludes EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, READ METADATA |

### Schema
P1: ALL PRIVILEGES, APPLY TAG, CREATE FEATURE, CREATE FLOW, CREATE FUNCTION, CREATE SECRET, CREATE TABLE, CREATE MODEL, CREATE SERVICE, CREATE VOLUME, CREATE MATERIALIZED VIEW, MANAGE, READ METADATA, EXTERNAL USE SCHEMA, USE SCHEMA; plus applied-to-children: DELETE, EXECUTE, INSERT, MODIFY, READ FEATURE, READ FLOW, READ SECRET, READ VOLUME, REFRESH, REFRESH FLOW, SELECT, UPDATE, WRITE FLOW, WRITE SECRET, WRITE VOLUME.

| Privilege | What it allows | Inherits down | Notes |
|---|---|---|---|
| USE SCHEMA | "Required to interact with any object inside a schema. Does not itself grant access to data." | n/a (usage) | Also need USE CATALOG on parent. Granting on catalog cascades to schemas |
| CREATE TABLE | "Create tables or views in a schema" | N | Docs recommend granting at schema level. Catalog grant covers any existing or future schema |
| CREATE MATERIALIZED VIEW | Create materialized views | N | |
| CREATE VOLUME / CREATE FUNCTION / CREATE MODEL / CREATE FEATURE / CREATE SECRET / CREATE SERVICE / CREATE FLOW (Beta) | Create that object type | N | |
| SELECT, MODIFY, INSERT, UPDATE, DELETE, EXECUTE, READ VOLUME, WRITE VOLUME, REFRESH, etc. | Apply to children | Y, "all current and future" children | |
| APPLY TAG | Tags | Y | |
| MANAGE | Manage privileges, ownership, drop | Y to children | |
| READ METADATA | Metadata visibility | Y | Needs USE CATALOG, not USE SCHEMA on same level |
| EXTERNAL USE SCHEMA | Temp credential for external engines | N | "schema owners do not have this privilege by default. Only the catalog owner can grant this privilege." |
| ALL PRIVILEGES | All schema-level privileges | | same exclusions |

### Table (managed, external, foreign)
P1: ALL PRIVILEGES, APPLY TAG, DELETE, INSERT, MANAGE, MODIFY, READ METADATA, SELECT, UPDATE. "INSERT, UPDATE, and DELETE are currently in Beta."

| Privilege | What it allows | Inherits | Notes |
|---|---|---|---|
| SELECT | "Query data from a table, view, materialized view" | Y (schema or catalog) | Needs USE CATALOG, USE SCHEMA |
| MODIFY | "Insert, update, and delete data in the table" | Y | "The user must also have SELECT on the table, USE SCHEMA ..., and USE CATALOG". Cannot be granted on a foreign table (read-only) |
| INSERT / UPDATE / DELETE | Fine-grained DML, "least-privilege alternative to MODIFY" | Y | Beta. MODIFY is composite, these are children |
| APPLY TAG | Tag table; also column tags | Y | |
| MANAGE | Privileges, ownership, drop | Y from container | |
| READ METADATA | Read-only metadata | Y | |
| ALL PRIVILEGES | "SELECT, MODIFY, and APPLY TAG" | | |

### View
P1: ALL PRIVILEGES, APPLY TAG, MANAGE, READ METADATA, SELECT.
| Privilege | What it allows | Inherits | Notes |
|---|---|---|---|
| SELECT | Query the view | Y, "SELECT granted at the schema or catalog level applies to all current and future views" (P2) | Needs USE CATALOG, USE SCHEMA |
| APPLY TAG, MANAGE, READ METADATA | as table | Y | |
| ALL PRIVILEGES | "SELECT and APPLY TAG" | | |
Creating a view needs CREATE TABLE on the schema ("Create tables or views in a schema").

### Materialized view
P1: ALL PRIVILEGES, APPLY TAG, MANAGE, READ METADATA, REFRESH, SELECT.
| Privilege | What it allows | Inherits | Notes |
|---|---|---|---|
| SELECT | Query results | Y | |
| REFRESH | "Manually trigger a refresh of a materialized view" | Y: "grant REFRESH on a schema to automatically grant REFRESH on all current and future materialized views" | Needs USE SCHEMA, USE CATALOG |
| CREATE MATERIALIZED VIEW | on schema or catalog | N | |
| ALL PRIVILEGES | "SELECT, REFRESH, and APPLY TAG" | | |
P2: "The permissions model for materialized views is the same as that of standard views ... Users with only SELECT and the appropriate usage privileges can query the stored results but cannot trigger a refresh."

### Metric view
No row in the P1 table. P2: "The permissions model for materialized views [sic] is the same as that of standard views. Users need SELECT and the appropriate usage privileges to query the metric view." Created with CREATE TABLE on schema (P9). See Open questions (P2 typo).

### Streaming table
No row in P1/P2. P8: query needs USE CATALOG, USE SCHEMA, SELECT; refresh needs ownership or SELECT plus MANAGE; creation needs CREATE TABLE on the schema.

### Volume
P1: ALL PRIVILEGES, APPLY TAG, MANAGE, READ METADATA, READ VOLUME, WRITE VOLUME.
| Privilege | What it allows | Inherits | Notes |
|---|---|---|---|
| READ VOLUME | "Read files and directories stored inside a volume" | Y | Needs USE CATALOG and USE SCHEMA |
| WRITE VOLUME | "Add, remove, or modify files and directories" | Y | |
| CREATE VOLUME | Create a volume (schema or catalog) | N | |
| CREATE EXTERNAL VOLUME | Create external volumes on an external location | N | on EXTERNAL LOCATION |
| ALL PRIVILEGES | READ VOLUME, WRITE VOLUME, APPLY TAG | | |
P2: "Unlike tables and views, volumes do not support SQL query operations".

### Function (UDF, procedure, registered model)
P1: ALL PRIVILEGES, APPLY TAG (models only), CREATE MODEL VERSION (models only), EXECUTE, MANAGE, READ METADATA.
| Privilege | What it allows | Inherits | Notes |
|---|---|---|---|
| EXECUTE | "Invoke a function or load a registered model for inference. Also lets you view function definitions and model metadata." For models: metadata for all versions and download model files | Y | Docs recommend granting on individual functions. Needs USE CATALOG, USE SCHEMA |
| CREATE FUNCTION | on schema or catalog | N | |
| CREATE MODEL | Create registered model (schema or catalog) | N | |
| CREATE MODEL VERSION | Register new version; "Does not grant permission to execute, modify, or add tags" | n/a | Models only |
| APPLY TAG | Models only; also version tagging | Y | |
| ALL PRIVILEGES | EXECUTE; for models also APPLY TAG and CREATE MODEL VERSION | | |

### Model
Same as function (see above). Grant with `GRANT EXECUTE ON FUNCTION prod.ml_team.iris_model TO `ml-team-acme`;` (P4). P2: "The permissions model for registered models is the same as that of functions."

### External location
P1: ALL PRIVILEGES, BROWSE, CREATE EXTERNAL TABLE, CREATE EXTERNAL VOLUME, CREATE FOREIGN SECURABLE, CREATE MANAGED STORAGE, EXTERNAL USE LOCATION, MANAGE, READ FILES, READ METADATA, WRITE FILES.
| Privilege | What it allows | Inherits | Notes |
|---|---|---|---|
| READ FILES | Read files directly from storage path | N (object level) | Docs recommend volumes and READ VOLUME instead. "READ FILES is also required for write operations" |
| WRITE FILES | Write files directly | N | "requires READ FILES to also be granted on the same external location"; with WRITE FILES only: PERMISSION_DENIED |
| CREATE EXTERNAL TABLE | Create external tables | N | Preferred over granting on storage credential |
| CREATE EXTERNAL VOLUME | Create external volumes | N | |
| CREATE MANAGED STORAGE | Set custom managed storage location for catalog or schema | N | |
| CREATE FOREIGN SECURABLE | Specify authorized paths when creating a foreign catalog | N | Also needs CREATE CATALOG on metastore and CREATE FOREIGN CATALOG on connection |
| EXTERNAL USE LOCATION | Temp credential for external engine | N | "ALL PRIVILEGES does not include ... external location owners do not have this privilege by default ... only users with the MANAGE privilege on the external location can grant" |
| BROWSE | Discover location metadata | Granted on object itself | |
| MANAGE, READ METADATA | | | |
| ALL PRIVILEGES | BROWSE, CREATE EXTERNAL TABLE, CREATE EXTERNAL VOLUME, CREATE FOREIGN SECURABLE, CREATE MANAGED STORAGE, READ FILES, WRITE FILES | | |

### Storage credential
P1: ALL PRIVILEGES, CREATE EXTERNAL LOCATION, CREATE EXTERNAL TABLE, MANAGE, READ FILES, READ METADATA, WRITE FILES.
CREATE EXTERNAL LOCATION is needed on both metastore and the credential. ALL PRIVILEGES = CREATE EXTERNAL LOCATION, CREATE EXTERNAL TABLE, READ FILES, WRITE FILES.

### Service credential
P1: ALL PRIVILEGES, ACCESS, CREATE CONNECTION, MANAGE, READ METADATA. ACCESS: "Use a service credential to access an external service." ALL PRIVILEGES = ACCESS and CREATE CONNECTION.

### Connection
P1: ALL PRIVILEGES, CREATE FOREIGN CATALOG, MANAGE, READ METADATA, USE CONNECTION. USE CONNECTION: "List and view connection details. Required to use remote_query against an external database." CREATE FOREIGN CATALOG: "Create foreign catalogs using a Lakehouse Federation connection." ALL PRIVILEGES = CREATE FOREIGN CATALOG and USE CONNECTION.

### Share
P1: "SELECT (Can be granted to RECIPIENT)". P2: "The SELECT privilege on a share is granted to a recipient (not to individual users)". Grant syntax: P5 says "Use GRANT ON SHARE to grant recipients access to shares" (separate statement, not detailed here).

### Recipient / Provider
P1: "None" (no grantable privileges). P2: "No privileges can be granted on a recipient object itself."

### Clean room
P1: ALL PRIVILEGES, BROWSE, EXECUTE CLEAN ROOM TASK, MANAGE, MODIFY CLEAN ROOM, READ METADATA.

### Other securables in P1
- External metadata: ALL PRIVILEGES, APPLY TAG, BROWSE, MANAGE, MODIFY, READ METADATA.
- Secret: ALL PRIVILEGES, APPLY TAG, MANAGE, READ METADATA, READ SECRET, WRITE SECRET (CREATE SECRET at catalog or schema). "BROWSE on the catalog lets users see secrets and their metadata, but not their values."
- Feature: ALL PRIVILEGES, MANAGE, READ FEATURE, READ METADATA.
- Flow (Beta): ALL PRIVILEGES, APPLY TAG, MANAGE, READ FLOW, READ METADATA, REFRESH FLOW, WRITE FLOW.
- Service (Beta): ALL PRIVILEGES, APPLY TAG, EXECUTE, MANAGE, READ METADATA.

### Other privilege names in the overview table (P1)
ACCESS, ALL PRIVILEGES, APPLY TAG, BROWSE, CREATE CATALOG, CREATE CLEAN ROOM, CREATE CONNECTION, CREATE EXTERNAL LOCATION, CREATE EXTERNAL METADATA, CREATE EXTERNAL TABLE, CREATE EXTERNAL VOLUME, CREATE FEATURE, CREATE FLOW, CREATE FOREIGN CATALOG, CREATE FOREIGN SECURABLE, CREATE FUNCTION, CREATE MANAGED STORAGE, CREATE MATERIALIZED VIEW, CREATE MODEL, CREATE MODEL VERSION, CREATE PROVIDER, CREATE RECIPIENT, CREATE SCHEMA, CREATE SECRET, CREATE SERVICE, CREATE SERVICE CREDENTIAL, CREATE SHARE, CREATE STORAGE CREDENTIAL, CREATE TABLE, CREATE VOLUME, DELETE, EXECUTE, EXECUTE CLEAN ROOM TASK, EXTERNAL USE LOCATION, EXTERNAL USE SCHEMA, INSERT, MANAGE, MANAGE ACCESS CONTROL, MANAGE ALLOWLIST, MODIFY, MODIFY CLEAN ROOM, READ FEATURE, READ FILES, READ FLOW, READ METADATA, READ SECRET, READ VOLUME, REFRESH, REFRESH FLOW, SELECT, SET SHARE PERMISSION, UPDATE, USE CATALOG, USE CONNECTION, USE MARKETPLACE ASSETS, USE PROVIDER, USE RECIPIENT, USE SCHEMA, USE SHARE, WRITE FILES, WRITE FLOW, WRITE SECRET, WRITE VOLUME.
Also: ASSIGN (on governed tags) is named in the APPLY TAG text only.

## 3. Parent privileges needed (usage privileges)

"USE CATALOG and USE SCHEMA are usage privileges. Generally, usage privileges are a prerequisite to interact with an object and its child objects in the hierarchy." (P3)
"All three are required. Having only the SELECT privilege on a table is not sufficient to read it if you lack USE CATALOG or USE SCHEMA on its parent objects." (P3)

| Operation | Required (P3 table) |
|---|---|
| Read table or view | USE CATALOG, USE SCHEMA, SELECT |
| Write table | USE CATALOG, USE SCHEMA, MODIFY |
| Create schema | USE CATALOG, CREATE SCHEMA on catalog |
| Create table | USE CATALOG, USE SCHEMA, CREATE TABLE on schema (or catalog) |
| Execute function | USE CATALOG, USE SCHEMA, EXECUTE |
| Read volume files | USE CATALOG, USE SCHEMA, READ VOLUME |
| Manage catalog | MANAGE on catalog, no usage privileges |
| Manage schema | USE CATALOG on catalog, MANAGE on schema |
| Manage table, view, volume, function | USE CATALOG, USE SCHEMA, MANAGE on the object |

MANAGE reduction: "you don't need a usage privilege at the level where MANAGE is granted ... On each of those higher levels, you can satisfy the requirement with USE CATALOG or USE SCHEMA, or with ownership or MANAGE." "Data-access privileges such as SELECT and MODIFY still require USE CATALOG and USE SCHEMA, even for users with MANAGE." (P3)
Gate: "Because only catalog and schema owners or users with the MANAGE privilege can grant these usage privileges, this prevents table owners from granting access outside approved boundaries." (P3)
Metastore, external location, storage credential, connection, service credential, share: no USE CATALOG or USE SCHEMA (not inside a catalog). External metadata: "not contained in a catalog or schema, so these usage privileges do not apply." (P1)

## 4. Inheritance (P3, P1, P2)

- "When you grant a privilege on a parent object, that privilege automatically applies to all current and future child objects." (P3)
- "A privilege granted on a catalog applies to all schemas in that catalog, and all tables, views, volumes, and functions in those schemas." Schema grants apply to all tables, views, volumes, functions in the schema.
- "Denials inherit downward the same way." Applies to manual GRANT and ABAC.
- Inherited: SELECT, MODIFY, INSERT, UPDATE, DELETE, READ VOLUME, WRITE VOLUME, EXECUTE, REFRESH, READ/WRITE SECRET, READ FEATURE, READ/REFRESH/WRITE FLOW, APPLY TAG, MANAGE, READ METADATA, USE SCHEMA (catalog to schemas), CREATE X (permits creating in any existing or future schema).
- Not inherited: "Privileges granted on a metastore do not inherit to child objects. Metastore-level grants control metastore-scoped operations like CREATE CATALOG and CREATE EXTERNAL LOCATION, not access to data within the metastore." Exception: READ METADATA ("inherits down to all objects in the metastore, and no usage privileges (USE CATALOG or USE SCHEMA) are required").
- "Ownership doesn't inherit downward in Unity Catalog. As the owner of an object, you're automatically granted all privileges on that object only. You don't automatically assume ownership of child objects created under your object. However, you do automatically get the MANAGE privilege on all new and existing child objects."
- BROWSE does not show as an inherited privilege in Catalog Explorer for schema and children.
- Does not inherit through objects: external location, storage credential, connection, share etc. have no child securables in the privilege model.

## 5. Ownership (P3, P4, P6, P7, P8, P9)

- "Every securable object in Unity Catalog has an owner. The owner can be a user, service principal, or group. The principal that creates an object becomes its initial owner." (P3)
- Owners: "Object owners can automatically perform all capabilities on the object they own. However, Azure Databricks doesn't explicitly grant the ALL PRIVILEGES privilege to the owner. This means you won't see ALL PRIVILEGES returned when listing permissions using the Databricks API or with a SHOW GRANTS command." (P3)
- Owner capabilities with no explicit grants (P3 table): all object capabilities; manage child objects ("functionally the same as having the MANAGE privilege on all child objects, but Azure Databricks doesn't explicitly assign"); grant and revoke; transfer ownership; drop.
- Owner usage privileges: "owners and users with MANAGE need the appropriate usage privileges on the object's parent containers, but not on the object itself." P3 table: owner "Requires usage privileges: No". [Possible tension: the row says No, the paragraph says parents are needed. See Open questions.]
- Owners still need explicit grants on child objects: "Because ownership doesn't inherit downward to child objects, owners still require explicit grants on those child objects." (P3, within the owner-vs-MANAGE paragraph)
- Only one owner: "Only one principal (user, service principal, or group)". MANAGE can go to many.
- Schema owners lack EXTERNAL USE SCHEMA by default; external location owners lack EXTERNAL USE LOCATION by default.
- Workspace catalog: "Workspace admins are the default owners of the workspace catalog." All workspace users get USE CATALOG on it and USE SCHEMA, CREATE TABLE, CREATE VOLUME, CREATE MODEL, CREATE FUNCTION, CREATE MATERIALIZED VIEW on its default schema. (P4)
- Who can grant (P4): "The owner of the object. The owner of the catalog or schema that contains the object. A user with the MANAGE privilege on the object. A metastore admin." Account admins can also grant on a metastore.
- Metastore admin: "taking ownership of any object in the metastore, which gives indirect access to all data in the metastore." (P2)
- View owner: "To view an object's owner: Any user with the BROWSE privilege on the object or a parent of the object can view the object owner." `DESCRIBE <securable-type> EXTENDED <catalog>.<schema>.<securable-name>;`

### Transfer
Syntax (P4): `ALTER <securable-type> <securable-name> OWNER TO <principal>;`  Example: `ALTER TABLE mycatalog.myschema.orders OWNER TO `accounting`;`  "METASTORE is not supported as a securable object in this command."
Who can transfer (P4): "the current owner, a metastore admin, the owner of the container (the catalog for a schema, the schema for a table), or a user with the MANAGE privilege on the object. OpenSharing share objects are an exception: only a metastore admin can transfer share ownership."
Restriction (P4): "To prevent privilege escalations, only a metastore admin can transfer ownership of a view, function, or model to any user, service principal, or group in the account. Current owners and users with the MANAGE privilege are restricted to transferring ownership to their username or to a group that they are member of."
Views and metric views (P6 ALTER VIEW): `ALTER VIEW v SET OWNER TO principal` ("SET is allowed as an optional keyword"). "If the principal is yourself, you must have the MANAGE privilege on the view. If the principal is a group, you must be a member of that group. In all other cases, you must be a metastore admin."
Group-owned views: "Transferring ownership of a view or metric view to a group enables collaborative editing. When a group owns a view or metric view, all group members can edit its definition while data access remains limited to what the group has permission to see." (P4)
Materialized views and streaming tables: P4: "created with Databricks SQL can have ownership transferred." P7/P8 ALTER: `ALTER MATERIALIZED VIEW ... SET OWNER TO principal` supported "for materialized views backed by a standalone pipeline created in Databricks SQL"; same for `ALTER STREAMING TABLE ... SET OWNER TO principal`. "Materialized views and streaming tables created with Lakeflow pipelines can't have their ownership directly transferred. Instead, change the run-as user of the pipeline ... At the next refresh, the run-as user becomes the owner." (P4)
Metric view with materializations: transfer only "to yourself, to an account group that you're a member of or have the Assume permission on, or to a service principal on which you have the Service Principal User role. This applies to metastore admins too." Command needs Databricks Runtime 19.13 or above on the warehouse (P9). "After the transfer, the previous owner loses the privileges that came with ownership, including SELECT and MANAGE on the metric view." New owner needs: USE CATALOG, USE SCHEMA, CREATE TABLE, CREATE MATERIALIZED VIEW (schema), SELECT on source tables (P9).
Also note the conflict in P8 text: "Renaming the table or changing the owner is not supported" appears under limitations in CREATE STREAMING TABLE, while ALTER STREAMING TABLE documents SET OWNER TO. See Open questions.

## 6. ALL PRIVILEGES and MANAGE (P1, P3, P5)

ALL PRIVILEGES:
- "a special privilege that allows a user to perform all capabilities on the securable object and its child objects. ALL PRIVILEGES implies all applicable privileges for a specific object type, and Azure Databricks doesn't explicitly grant each individual privilege."
- Excludes: "ALL PRIVILEGES does not include the EXTERNAL USE SCHEMA, EXTERNAL USE LOCATION, MANAGE, or READ METADATA privileges."
- Implied per type: table SELECT, MODIFY, APPLY TAG; view SELECT, APPLY TAG; materialized view SELECT, REFRESH, APPLY TAG; volume READ VOLUME, WRITE VOLUME, APPLY TAG; function EXECUTE (models also APPLY TAG, CREATE MODEL VERSION); feature READ FEATURE; flow READ FLOW, REFRESH FLOW, WRITE FLOW, APPLY TAG; connection CREATE FOREIGN CATALOG, USE CONNECTION; external location BROWSE, CREATE EXTERNAL TABLE, CREATE EXTERNAL VOLUME, CREATE FOREIGN SECURABLE, CREATE MANAGED STORAGE, READ FILES, WRITE FILES; external metadata APPLY TAG, BROWSE, MODIFY; service credential ACCESS, CREATE CONNECTION; storage credential CREATE EXTERNAL LOCATION, CREATE EXTERNAL TABLE, READ FILES, WRITE FILES; catalog and schema: all catalog or schema level privileges.
- SHOW GRANTS returns only "ALL PRIVILEGES", not the implied ones. Revoking removes the grant and implied individual privileges; the four excluded privileges are unaffected.
- "ALL PRIVILEGES is evaluated at the time permissions checks are made ... an existing ALL PRIVILEGES grant automatically includes any new privileges applicable to the securable object, and all new and existing child objects."
- Applicable object types for ALL PRIVILEGES (P1): CONNECTION, EXTERNAL LOCATION, EXTERNAL METADATA, FEATURE, FLOW, FUNCTION, MATERIALIZED VIEW, SECRET, SERVICE CREDENTIAL, STORAGE CREDENTIAL, TABLE, VIEW, VOLUME; containers SCHEMA, CATALOG. (Also appears in the P1 table for clean room, service.)

MANAGE:
- "Allows a user to manage privileges on, transfer ownership of, and delete an object without being the owner." For a flow also rename; for views, RENAME TO requires MANAGE (P6).
- "Users with MANAGE are not automatically granted all privileges on the object. They must be granted each specific privilege separately, but users with MANAGE can explicitly grant themselves these privileges."
- "If MANAGE is granted on a container object, the user also gets MANAGE on all child objects."
- Applicable: CLEAN ROOM, CONNECTION, EXTERNAL LOCATION, EXTERNAL METADATA, FEATURE, FLOW, FUNCTION, MATERIALIZED VIEW, SECRET, SERVICE CREDENTIAL, STORAGE CREDENTIAL, TABLE, VIEW, VOLUME; SCHEMA, CATALOG. (Metastore: not MANAGE.)
- Child privileges: READ METADATA and MANAGE ACCESS CONTROL. "Composite and child privileges are granted and revoked independently." MANAGE ACCESS CONTROL "can be denied, through an ABAC DENY policy, but not granted."
- Not in ALL PRIVILEGES: "To avoid accidental privilege escalation, the ALL PRIVILEGES privilege doesn't include the MANAGE privilege."
- Owner vs MANAGE table (P3): owner has all capabilities, no usage privileges needed; MANAGE needs usage privileges on parents; owner only one principal.

## 7. BROWSE (P1, P2, P3)

- "a special privilege that allows users to discover and view metadata about objects without granting access to the underlying data. Users with BROWSE can: See that an object exists; View its name, description, and tags; Request access to it."
- Applicable object types: CLEAN ROOM, EXTERNAL LOCATION, EXTERNAL METADATA; container: CATALOG.
- "For data objects (tables, views, volumes, functions, and secrets), BROWSE can be granted at the catalog level only. It allows you to discover and view all objects within that catalog, but it won't explicitly appear as an inherited privilege when viewing permissions on schemas and child objects in Catalog Explorer."
- "Users with BROWSE do not need usage privileges like USE CATALOG or USE SCHEMA to discover and view metadata."
- Does not allow: reading data (no SELECT). "BROWSE doesn't expose" security-sensitive metadata that READ METADATA does (grants, row filters and column masks, ABAC policies, view and function definitions, credential details). Does not show secret values (P1).
- Also lets a user see the object owner (P4).
- Recommendation: "granting BROWSE on catalogs to the All account users group".
- Grant: `GRANT BROWSE ON CATALOG <catalog> TO `account users`;` (the syntax follows the GRANT form; the docs do not show this exact statement.)

## 8. SQL syntax as shown in docs

GRANT (P5): `GRANT privilege_types ON securable_object TO principal` where privilege_types is `{ ALL PRIVILEGES | privilege_type [, ...] }`.
P4 form: `GRANT <privilege-type> ON <securable-type> <securable-name> TO <principal>`
Examples (P4):
```
GRANT CREATE TABLE ON SCHEMA main.default TO `finance-team`;
GRANT USE SCHEMA ON SCHEMA main.default TO `finance-team`;
GRANT USE CATALOG ON CATALOG main TO `finance-team`;
GRANT EXECUTE ON FUNCTION prod.ml_team.iris_model TO `ml-team-acme`;
GRANT <privilege-type> ON METASTORE TO <principal>;
```
P3: `GRANT USE CATALOG, USE SCHEMA, SELECT ON CATALOG sales TO finance_team;`
P5 examples: `GRANT ALL PRIVILEGES ON TABLE forecasts TO finance;` , `GRANT SELECT ON TABLE t TO `fab9e00e-ca35-11ec-9d64-0242ac120002`;` (service principal by applicationId).

REVOKE (P4): `REVOKE <privilege-type> ON <securable-type> <securable-name> FROM <principal>`; example `REVOKE CREATE TABLE ON SCHEMA main.default FROM `finance-team`;` and `REVOKE <privilege-type> ON METASTORE FROM <principal>;`. "A REVOKE statement succeeds even if the specified privileges were not granted in the first place."

SHOW GRANTS (P5): `SHOW GRANTS [ principal ] ON securable_object` ("You can also use GRANT as an alternative for GRANTS"). Returns principal, actionType, objectType, objectKey. "Displays all privileges (inherited, denied, and granted) that affect the securable object." Who can run: workspace admin or owner; READ METADATA or MANAGE plus usage privileges on parents; or the principal themself. Own grants: `SHOW GRANTS `<user>@<domain-name>` ON <securable-type> <securable-name>`. Metastore: `SHOW GRANTS [principal] ON METASTORE`. Example output in P4 shows finance-team CREATE TABLE and USE SCHEMA on SCHEMA main.default. Also P4: "users with the MANAGE privilege on an object cannot view all grants for that object in the INFORMATION_SCHEMA" (shows only their own).

securable_object keywords (P5 /sql-ref-privileges): `CATALOG [catalog_name] | CONNECTION connection_name | CLEAN ROOM clean_room_name | EXTERNAL LOCATION location_name | EXTERNAL METADATA metadata_name | FUNCTION function_name | METASTORE | PROCEDURE procedure_name | SCHEMA schema_name | SHARE share_name | [STORAGE | SERVICE] CREDENTIAL credential_name | [TABLE] table_name | MATERIALIZED VIEW view_name | VIEW view_name | VOLUME volume_name`. "You can also specify SERVER instead of CONNECTION and DATABASE instead of SCHEMA." "TABLE table_name: Controls access to a managed or external table." "FUNCTION function_name: Controls access to a user-defined function or an MLflow registered model."
Permission to grant (P5): "you must be its owner or have the MANAGE privilege on the object, plus the required usage privileges on its parent containers."
Ownership transfer: `ALTER <securable-type> <securable-name> OWNER TO <principal>;`

Which keyword for each relation object:
| Object | Keyword shown in docs | Source |
|---|---|---|
| Table | `TABLE` (optional word: `[TABLE] table_name`) | P5 |
| View | `VIEW view_name` | P5 |
| Materialized view | `MATERIALIZED VIEW view_name` | P5 |
| Metric view | `GRANT MANAGE ON TABLE my_catalog.my_schema.my_metric_view TO ...` (P9 materialization page). Databricks CLI: `databricks grants update table my_catalog.my_schema.my_metric_view` | P9 |
| Streaming table | No GRANT example found. P5 has no STREAMING TABLE keyword | NOT FOUND |
| Foreign catalog | `CATALOG` presumably; no explicit doc statement | NOT FOUND |
| Registered model | `FUNCTION` | P4, P5 |
| Share (grant to recipient) | `GRANT ON SHARE` separate statement | P5 (not fetched) |
Metric view ALTER form: `ALTER VIEW my_catalog.my_schema.my_metric_view SET OWNER TO `<principal>`;` (P9).

## 9. What owners and readers need on sources (P6, P7, P8, P9, P2)

View (P2, P6):
- Reader: "SELECT on the view itself, USE CATALOG on its parent catalog, and USE SCHEMA on its parent schema" for all compute. "The user doesn't need privileges on the underlying tables that the view queries. The view owner's privileges are used to resolve the underlying tables at query time." (P2)
- "For all views, permission checks are performed on both the view itself and the underlying tables and views ... Unity Catalog checks the view owner's permissions on the underlying data" for SQL warehouses, standard compute, and dedicated compute on Databricks Runtime 15.4 LTS and above with fine-grained access control enabled.
- "For dedicated compute on Databricks Runtime 15.3 and below, Unity Catalog checks both the view owner's permissions and the view user's permissions"; reader then needs SELECT on all referenced tables and views plus USE CATALOG and USE SCHEMA on their parents.
- "the view owner must maintain permissions on the underlying data in order for view users to access the view."
- Serverless: "allows access to a view without requiring permissions on its underlying tables and views."
- Owner-only operations: SET TBLPROPERTIES, UNSET TBLPROPERTIES, AS query, WITH SCHEMA. RENAME TO needs MANAGE. SET TAGS needs APPLY TAG.

Materialized view (P2, P7):
- "The permissions model for materialized views is the same as that of standard views." Readers: SELECT plus usage privileges. Refresh: "The owner, and any user who has been granted both the SELECT and REFRESH privileges ... can refresh" (P7). Drop: owner or MANAGE. Creator is owner. Standalone MV creation needs the source permissions via "Requirements for standalone pipelines" (page not fetched). NOT FOUND: exact source-table privilege wording for MV owner on P7 (only the streaming table page states it).

Streaming table (P8):
- Creator is owner and needs "SELECT privilege over the base tables", USE CATALOG, USE SCHEMA, CREATE TABLE on the schema.
- "The owner of the streaming table must have the SELECT privilege over the base tables referenced by the streaming table."
- Refresh: USE CATALOG, USE SCHEMA, and "Ownership of the streaming table, or both the SELECT and MANAGE privileges". "On serverless general compute, only the owner can refresh a streaming table."
- Query: USE CATALOG, USE SCHEMA, SELECT on the streaming table.
- "row filter functions run with the definer's rights (as the table owner)."

Metric view (P2, P9):
- Create: SELECT on source table-like asset or query, CREATE TABLE and USE SCHEMA on the schema, USE CATALOG, CAN USE on a SQL warehouse or compute with Databricks Runtime 17.3 or above. "You must have at least SELECT privileges on any referenced asset." (P9 data-modeling)
- Reader: "Users need SELECT and the appropriate usage privileges to query the metric view. The metric view owner's privileges are used to resolve the underlying data sources at query time." (P2)
- Materialization: runs as owner; owner needs the privileges listed above; not allowed when source or view uses RLS, column masks or ABAC.

## Open questions and NOT FOUND

- NOT FOUND: a governed tag securable or its privileges (only "ASSIGN privilege on the governed tag" in the APPLY TAG text of P1; /data-governance/unity-catalog/abac/governed-tags returned 404). Not fetched further.
- NOT FOUND: business semantics objects, pipelines as securables, a generic "credentials" securable beyond storage and service credentials.
- NOT FOUND: a P1 table row for Metric view, Streaming table, Foreign catalog, Model version. Model version is covered under Model/Function text only.
- NOT FOUND: a GRANT example for a streaming table; a STREAMING TABLE or METRIC VIEW keyword in the securable_object list.
- NOT FOUND: an explicit statement that foreign catalogs are granted via CATALOG.
- NOT FOUND: a verbatim BROWSE grant example in the docs (the BROWSE line above is derived from the GRANT form).
- NOT FOUND: the full "GRANT ON SHARE" syntax (page not fetched).
- NOT FOUND: MV owner source-table privilege on the MV page (/ldp/dbsql/materialized links to "Requirements for standalone pipelines", not fetched).
- Disagreement: owner and usage privileges. P3 table row "Requires usage privileges: Owner = No" vs P3 text "owners and users with MANAGE need the appropriate usage privileges on the object's parent containers, but not on the object itself." Both on https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/access-control/permissions-concepts . Treat as unresolved; test before stating.
- Disagreement: P8 CREATE STREAMING TABLE limitation "Renaming the table or changing the owner is not supported." (/sql/language-manual/sql-ref-syntax-ddl-create-streaming-table) vs ALTER STREAMING TABLE `SET OWNER TO` (/sql/language-manual/sql-ref-syntax-ddl-alter-streaming-table) and P4 /manage-privileges/ ("Materialized views and streaming tables created with Databricks SQL can have ownership transferred").
- Page typo: P2 metric view section says "The permissions model for materialized views is the same as that of standard views" (should read metric views) at /securable-objects.
- P5 GRANT page (/sql/language-manual/security-grant) says "Grant all privileges applicable..." and gives the example `GRANT CREATE ON SCHEMA my_schema ...`; P1 names the privilege CREATE TABLE etc. (no bare CREATE listed in P1). Use P1 names.
- P1 inconsistency: BROWSE is listed in the Catalog row and in the External location row; Catalog row "Applicable container objects: CATALOG". Consistent, but external locations list BROWSE as a grantable privilege on the object while the data-object list says catalog level only. Not a conflict, noted for the article.
- P1 EXTERNAL USE SCHEMA: the overview says "Granted at the catalog level" for BROWSE only; EXTERNAL USE SCHEMA appears in both the catalog list and the schema list, but "Applicable container objects: SCHEMA" in detail.
- Docs say "Beta" for INSERT, UPDATE, DELETE, flows, services; verify before claiming GA.
- Docs rename: pages say "OpenSharing" where older docs say Delta Sharing.

---

# Facts 3: bindings, filters/masks/ABAC, workspace object ACLs, run-as layers

Source: official Azure Databricks docs on learn.microsoft.com, fetched 2026-12-03. Base: https://learn.microsoft.com/en-us/azure/databricks
Page "last updated" dates: access-control ACL page 2026-12-01; jobs/privileges 2026-12-02; row filters page 2026-11-06; ABAC index 2026-11-30.
Quotes are exact. "NOT FOUND" means not in the pages fetched (see Open questions).

Short names used below: ACL = /security/auth/access-control/ ("Access control lists").

## A. Unity Catalog extras

### A1. Workspace bindings
Page: /catalogs/binding (title "Workspace-catalog binding"); /connect/unity-catalog/cloud-storage/manage-storage-credentials; /connect/unity-catalog/cloud-storage/manage-external-locations

| Item | Catalog | Storage credential | External location | Service credential |
|---|---|---|---|---|
| What binding does | "restrict a catalog to one or more specific workspaces. Access from an unbound workspace is denied, even for users with explicit privilege grants on the catalog." | "allow access to a storage credential only from specific workspaces" (users with e.g. CREATE EXTERNAL LOCATION can exercise it only from bound workspaces) | "allow access to an external location only from specific workspaces" (e.g. READ FILES, CREATE EXTERNAL TABLE) | "restrict which workspaces can use specific cloud service credentials" (/catalogs/binding; detail page not fetched) |
| Default | "all catalogs are accessible by default from any workspace attached to the same metastore"; CLI: "The default isolation-mode is OPEN to all workspaces attached to the metastore." | "By default, a storage credential is accessible from all of the workspaces in the metastore." | "By default, an external location is accessible from all of the workspaces in the metastore." | NOT FOUND |
| Exception to default | Default workspace catalog (auto-created) "is bound only to its own workspace by default" | none stated | none stated | |
| Who sets it | "Metastore admin, catalog owner, or MANAGE on the catalog." Viewing bindings: READ METADATA on the catalog. "Defining or editing bindings requires MANAGE or ownership." | "Metastore admin, storage credential owner, or MANAGE on the storage credential." View: READ METADATA | "Metastore admin, external location owner, or MANAGE on the external location." View: READ METADATA | |
| Read-only vs read-write | Yes. "optionally restrict that workspace to read-only access. All write operations from that workspace to the catalog are blocked." CLI binding_type "BINDING_TYPE_READ_WRITE" (default) or "BINDING_TYPE_READ_ONLY". UI: "Change access to read-only" / "Change access to read & write" | "Read-only binding (BINDING_TYPE_READ_ONLY) is not available for storage credentials." | "Read-only binding (BINDING_TYPE_READ_ONLY) is not available for external locations." | |
| When checked | Every access (platform-wide: information schema, lineage, Catalog Explorer show only assigned catalogs) | "the workspace binding on the storage credential is checked only when the external location is created. After the external location is created, it functions independently" | "Workspace bindings are referenced at the point when privileges against the external location are exercised"; external table creation also checks "Is the catalog myCat bound to myWorkspace with access level Read & Write?"; "If the external location is subsequently unbound from myWorkspace, then the external table continues to function." | |
| Visibility of unbound | "metastore admins can see all catalogs in a metastore, and catalog owners can see all catalogs they own... Catalogs that aren't assigned to the workspace appear grayed out, and no child objects are visible or queryable." | "appear unavailable" | "appear grayed out" | |

Commands (catalog): `databricks catalogs update <my-catalog> --isolation-mode ISOLATED`, then `databricks workspace-bindings update-bindings catalog <my-catalog> --json '{"add":[{"workspace_id":<id>,"binding_type":<type>}], "remove":[...]}'`; list with `get-bindings`. Storage credential / external location use `update-bindings storage-credential|external-location` (no binding_type).
Release status: no Beta/Preview/GA label on any of the three pages. Status NOT STATED.
Interaction with dashboards (/dashboards/share/): "Account users who are not members of a workspace cannot access dashboard data from workspace-bound securables, such as workspace-bound catalogs, even if they have permissions to the underlying tables or catalogs." Same in /ai-bi/admin: "account users cannot access data from workspace-bound securables, such as workspace-bound catalogs."
Workspace admins note (/catalogs/binding): if the default workspace catalog is unbound or bound elsewhere, "you must grant any required permissions manually... because the workspace admins group is a workspace-local group."

### A2. Table-level row filters and column masks
Pages: /data-governance/unity-catalog/filters-and-masks/ (overview, "Row filters and column masks"); /data-governance/unity-catalog/filters-and-masks/manually-apply

| Item | Fact |
|---|---|
| Definition | "Row filters and column masks are Unity Catalog access controls that restrict the rows and column values a user can see at query time." Row filter = SQL UDF; "Rows where the function returns FALSE are excluded". Column mask = SQL UDF; "Each column can have one mask." |
| Release status | No Beta/Preview label on the page. GA/Beta NOT STATED. (Some sub-features are Beta: time travel with ABAC, ABAC on views.) |
| Syntax, row filter | `ALTER TABLE <table_name> SET ROW FILTER <function_name> ON (<column_name>, ...);` also `ON (<constant_literal>, ...)`; `ALTER TABLE <table_name> DROP ROW FILTER;` |
| Syntax, column mask | `ALTER TABLE <table_name> ALTER COLUMN <col_name> SET MASK <mask_func_name> USING COLUMNS <additional_columns>;` `... DROP MASK;` Can also be set in CREATE TABLE. |
| Privileges to assign | "you must have the EXECUTE privilege on the function, USE SCHEMA on the schema, and USE CATALOG on the parent catalog." At create: "CREATE TABLE privilege on the schema." Existing table: "you must be the table owner, or have both the MANAGE and SELECT privileges on the table." Schema change in same statement: also MODIFY. |
| Managed by | "managed by the table owner"; comparison table: "ALTER TABLE by the table owner or a user with MANAGE". Table owners can modify or remove them (/abac-vs-rls-cm). |
| Neither grants access | "Neither approach grants access to data on its own — both add restrictions on top of existing object-level privileges. You must grant base table access separately" (/abac/abac-vs-rls-cm) |
| Drop order | "You must perform the ALTER TABLE ... DROP ROW FILTER command before you drop the function. If you don't, the table will be in an inaccessible state." |
| Materialized views / streaming tables | /ldp/unity-catalog: "Row filters and column masks on materialized views and streaming tables should be added, updated, or dropped through the CREATE OR REFRESH statement." "Refresh as owner: When a pipeline update refreshes a materialized view or streaming table, row filter and column mask functions run with the pipeline owner's rights." "Query: ... functions that check user context (such as CURRENT_USER and IS_MEMBER) are evaluated using the invoker's user context." Standalone MV (/views/materialized): "you can also mask columns or filter rows based on the permissions of the querying user... use the ROW FILTER and MASK syntax during the creation of the materialized view." |
| Views | Limitation: "You cannot apply row-level security or column masks to a view." (table-level only; ABAC on views is Beta, see A3) |
| Dashboards | /dashboards/manage: "When a dashboard is published with Individual data permissions, each viewer's Unity Catalog permissions determine which rows they can see. Row filters and column masks applied to the underlying tables in Unity Catalog are automatically enforced per user." "When a dashboard is published with Share data permissions, all viewers see data through the publisher's permissions, so row-level security based on viewer identity does not apply." |
| Genie | /genie-agents/set-up: "Row filters and column masks defined in Unity Catalog are enforced per user automatically, regardless of how the Genie Agent is shared." |
| Metric views | /metric-views/materialization: "You can't materialize a metric view when the view or any of its source tables uses row-level security (RLS), column masks, or attribute-based access control (ABAC) policies." Other metric view effect of table-level filters at query time: NOT FOUND. |
| Limits (selected, exact) | "Databricks Runtime versions below 12.2 LTS do not support row filters or column masks."; "You cannot use Iceberg REST catalog or Unity REST APIs to access tables with row filters or column masks, except for reads from external engines through cross-engine ABAC."; "Delta Lake APIs are not supported."; "OpenSharing providers cannot share tables with table-level row filters or column masks."; "Path-based access to files in tables with policies is not supported."; "Time travel isn't supported with table-level row filters or column masks."; "Deep and shallow clones are not supported on tables that have row-level security or column masks."; "You cannot create an AI Search index from a table that has row filters or column masks applied."; "Row filters and column masks cannot reference tables that also have active row filters or column masks."; dedicated access mode: not on DBR 15.3 or below; uses serverless FGAC. |
| Performance | "Only one distinct row filter can resolve at runtime for a given user and table" |

### A3. ABAC (attribute-based access control)
Pages: /data-governance/unity-catalog/abac/ (index), /abac/policies, /abac/core-concepts, /abac/requirements, /abac/abac-vs-rls-cm, /abac/metastore-policies, /abac/deny-policies, /abac/grant-policies

Definition (index): "Attribute-based access control (ABAC) is an access control model in Unity Catalog where access is determined by evaluating attributes. Attributes can describe the data (governed tags), the user running the query (identity attributes, Beta), or the request (context attributes, Beta)."

Release status as the docs state:
| Feature | Status stated | URL |
|---|---|---|
| Row filter and column mask policies on tables (incl. streaming tables, materialized views) | No label on the pages (GA/Beta NOT STATED on the page) | /abac/core-concepts, /abac/policies |
| Row filter/column mask policies on views | "Applying ABAC policies to views is in Beta. To use it, a workspace admin must enable the ABAC on Views preview from the workspace settings Previews page, and you must use Databricks Runtime 19 or above." | /abac/requirements |
| Metastore-level policies | Beta | /abac/metastore-policies, /abac/ |
| Identity attributes | Beta ("an account admin must turn on the Identity Attributes in ABAC Policies preview") | /abac/core-concepts |
| Context attributes | Beta ("UC ABAC Context Attributes preview") | /abac/core-concepts |
| GRANT policies | Models and services: "generally available" (release notes Aug 2026); agent services and skills Beta ("The other securable types in this table are generally available.") | /abac/grant-policies |
| DENY policies | Beta (scoped to MANAGE ACCESS CONTROL) | /abac/deny-policies |
| Time travel with ABAC | Beta | release notes Sep 2026; /abac/policies links |
| Cross-engine ABAC | "generally available" | release notes Oct 2026 (https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/2026/october) |

Syntax (/abac/policies):
```
CREATE [OR REPLACE] POLICY policy_name
ON { METASTORE | CATALOG catalog_name | SCHEMA schema_name | TABLE table_name }
[COMMENT description]
{ row_filter_body | column_mask_body }
-- Row filter body:
ROW FILTER function_name TO principal [, ...] [EXCEPT principal [, ...]] FOR TABLES
[WHEN condition] [MATCH COLUMNS condition [[AS] alias] [, ...]] [USING COLUMNS (function_arg [, ...])]
-- Column mask body:
COLUMN MASK function_name TO principal [, ...] [EXCEPT principal [, ...]] FOR TABLES
[WHEN condition] [MATCH COLUMNS condition [[AS] alias] [, ...]] ON COLUMN alias [USING COLUMNS (function_arg [, ...])]
```
Also `DROP POLICY policy_name ON {METASTORE|CATALOG|SCHEMA|TABLE} name`, `SHOW [EFFECTIVE] POLICIES ON ...`, `DESCRIBE POLICY ... ON ...`. Conditions use `has_tag('tag')` and `has_tag_value('tag','value')`. "FOR TABLES: Specifies that the policy targets tables, including views... There is no separate FOR VIEWS or ON VIEW syntax."

Privileges and who can create (/abac/policies, /abac/core-concepts):
| Action | Required |
|---|---|
| Create/edit/delete a policy | "MANAGE on the securable object where the policy is attached (catalog, schema, or table) or own the securable object, and EXECUTE on the UDF that implements the filtering or masking logic." |
| UDF alternative | "a user-defined function (UDF) in Unity Catalog that you have EXECUTE on, or a SQL function that you define inline when creating the policy." |
| Metastore-level policy | "you must be a metastore admin" |
| View policies (show/describe) | "READ METADATA or MANAGE on the securable object, or object ownership." |
| Query ABAC_POLICY_DEFINITIONS | "You only see policies when you have MANAGE on the securable where the policy is attached." |
| Governed tags | create: "Account admin, or a user with CREATE permission for tags at the account level"; assign: "ASSIGN on the tag, and APPLY TAG on the object." |
| Compute | "Databricks Runtime 16.4 or above, or serverless compute." Standard on DBR 16.4+; dedicated on 16.4+ with FGAC filtering enabled. |
| Users querying | "users must be granted permissions on the table, such as SELECT, through a direct object grant. These policies filter records or mask columns for tables the user can already access." |
| Governance | "A policy defined at the catalog level applies to all tables in that catalog, and individual table owners can't remove, modify, or bypass it." |

Quotas (/abac/requirements): policies per metastore (all objects) 10,000; per metastore attached directly (Beta) 100; per catalog 100; per schema 100; per table 50; principals per policy (TO and EXCEPT) 20; MATCH COLUMNS conditions 6 (row filter) / 3 (column mask).

Effect on materialized views, streaming tables, metric views, dashboards:
| Object | Effect (exact) | URL |
|---|---|---|
| Materialized views / streaming tables | Supported securable types for row filter/column mask policies ("Tables, including streaming tables, materialized views, and views (Beta)"). "When a pipeline refreshes a materialized view or streaming table, it evaluates policies using the pipeline owner's or run-as identity. If that identity is subject to an ABAC policy, the materialized view or streaming table permanently contains masked or filtered data. To avoid this, add the pipeline owner or run-as identity to the EXCEPT clause of ABAC policies associated with all the tables being read during the pipeline refresh." | /abac/requirements |
| Metric views | "Metric views are not supported: You can't apply ABAC policies to metric views." (under the ABAC-on-views Beta). Materializing a metric view fails if the view or its source tables use RLS, column masks or ABAC. | /abac/requirements, /metric-views/materialization |
| Dashboards | Same per-viewer enforcement as table-level filters when published with Individual data permissions (no ABAC-specific dashboard text found). | /dashboards/manage |
| Genie | Enforced per user (see A2); context attributes "can be used to identify external agents, not for Genie." | /genie-agents/set-up, /abac/core-concepts |
| AI Search indexes | "ABAC policies on a source table don't apply to AI Search indexes created from that table." | /abac/requirements |
| Clones | "Deep and shallow clones aren't supported on tables with ABAC policies." Use a principal in every policy's EXCEPT clause. | /abac/requirements |
| Conflicts | "If multiple distinct row filters or column masks apply to the same user and table or column, Azure Databricks blocks access and returns an error." ABAC + table-level filter with different functions also blocked. | /abac/requirements, /abac/abac-vs-rls-cm |
| Views stacking | "A single query can layer at most 20 policies" (views Beta). "CREATE OR REPLACE VIEW drops governed tags and directly attached policies" | /abac/requirements |
| Older runtimes | "Standard and dedicated compute on Databricks Runtime versions earlier than 16.4 can't access ABAC-secured tables." | /abac/requirements |

## B. Workspace object access control lists

Source for all tables: ACL page https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ unless noted. Levels are listed in the docs' column order (lowest to highest as presented). The docs table header includes NO PERMISSIONS as first column for every object except Secret ACLs and Feature tables.

### B0. General rules
- "Workspace admins have the CAN MANAGE permission on all objects in their workspace, which gives them the ability to manage permissions on all objects in their workspaces. Users automatically have the CAN MANAGE permission for objects that they create."
- Folders: "Objects in a folder inherit all permissions settings of that folder. For example, a user that has the CAN RUN permission on a folder has CAN RUN permission on the alerts in that folder."
- "If you grant a user access to an object inside the folder, they can view the parent folder's name, even if they do not have permissions on the parent folder."
- Upcoming (note on ACL page): "In an upcoming release, account group membership also affects workspace object permissions. Members inherit permissions on workspace objects, such as jobs, notebooks, and folders, from all account groups of which they are a member, regardless of whether those groups are assigned to the workspace."
- Who can change permissions: the "Modify permissions" row is checked only for the top level(s): CAN MANAGE (all objects), plus IS OWNER for jobs, pipelines, SQL warehouses; MANAGE for secrets.
- Special folders (/workspace/workspace-browser): "By default, the Workspace root folder and all of its contained objects are available to all users." "Shared ... All users have full permissions for all objects in Shared. Don't store sensitive objects in Shared, including notebooks used by jobs that run as another identity." User home folder: "By default objects in this folder are private to that user."
- Folder-inheriting object types stated in docs: alerts (ACL page), dashboards ("Dashboards inherit the workspace permissions set on the enclosing folder", /dashboards/share/), Genie Agents ("Like other workspace objects, they inherit permissions from their enclosing folder", /genie-agents/set-up), jobs and pipelines in folders (Beta: "Inherits permissions from its folder, in addition to permissions granted on it directly", /jobs/workspace-folders), notebooks/files/queries are placed in folders per /workspace/workspace-browser. Explicit per-type inheritance list: NOT FOUND beyond these.
- "The workspace UI refers to view-only access as CAN VIEW, while the Permissions API uses CAN READ to represent the same level of access." (dashboards, files, folders, notebooks)

### B1. Permission levels per object type
| Object type (docs heading) | Levels in order | Notes |
|---|---|---|
| Alerts | NO PERMISSIONS, CAN RUN, CAN MANAGE | |
| Compute (clusters) | NO PERMISSIONS, CAN VIEW (Beta), CAN ATTACH TO, CAN RESTART, CAN MANAGE | "CAN VIEW is in Beta. To use CAN VIEW, the Can view compute permission workspace preview must be enabled." |
| Dashboards | NO PERMISSIONS, CAN VIEW/CAN READ, CAN RUN, CAN EDIT, CAN MANAGE | |
| Database instance (Lakebase Provisioned) | NO PERMISSIONS, CAN CREATE, CAN USE, CAN MANAGE | "All workspace users automatically inherit CAN CREATE permission. This permission cannot be assigned or removed." |
| Lakebase projects (Autoscaling): project, branch, snapshot, endpoint, operation ACLs | NO PERMISSIONS, CAN CREATE, CAN USE, CAN MANAGE | "Workspace admins automatically inherit the CAN MANAGE permission on all Lakebase project resources." |
| Lakeflow pipelines | NO PERMISSIONS, CAN VIEW, CAN RUN, CAN EDIT (Beta), CAN MANAGE, IS OWNER | CAN EDIT "available only for pipelines in workspace folders, when the Jobs & Pipelines in folders preview is enabled"; cannot edit run-as |
| Feature tables (non-UC workspaces) | CAN VIEW METADATA, CAN EDIT METADATA, CAN MANAGE | no NO PERMISSIONS column |
| Files | NO PERMISSIONS, CAN VIEW*, CAN RUN, CAN EDIT, CAN MANAGE | |
| Folders | NO PERMISSIONS, CAN VIEW*, CAN EDIT, CAN RUN, CAN MANAGE | column order is CAN EDIT then CAN RUN in the docs |
| Genie Code chat | NO PERMISSIONS, CAN VIEW, CAN MANAGE | |
| Genie Agent (formerly Genie Spaces) | NO PERMISSIONS, CAN VIEW, CAN RUN, CAN EDIT, CAN MANAGE | "For a Genie Agent, CAN VIEW and CAN RUN grant the same abilities." |
| Git folders | NO PERMISSIONS, CAN READ, CAN RUN, CAN EDIT, CAN MANAGE | |
| Jobs | NO PERMISSIONS, CAN VIEW, CAN MANAGE RUN, CAN EDIT (Beta), IS OWNER, CAN MANAGE | column order as in docs (IS OWNER before CAN MANAGE) |
| MLflow experiment, notebook experiments | NO PERMISSIONS, CAN READ, CAN RUN, CAN EDIT, CAN MANAGE | "Changing these permissions also modifies the permissions on the notebook that corresponds to the experiment." |
| MLflow experiment, workspace experiments | NO PERMISSIONS, CAN READ, CAN EDIT, CAN MANAGE | |
| MLflow registered models (non-UC workspaces) | NO PERMISSIONS, CAN READ, CAN EDIT, CAN MANAGE STAGING VERSIONS, CAN MANAGE PRODUCTION VERSIONS, CAN MANAGE | "in workspaces that are not enabled for Unity Catalog. If your workspace is enabled for Unity Catalog, use Unity Catalog privileges instead." |
| Notebooks | NO PERMISSIONS, CAN VIEW*, CAN RUN, CAN EDIT, CAN MANAGE | |
| Instance pools | NO PERMISSIONS, CAN ATTACH TO, CAN MANAGE | |
| Queries | NO PERMISSIONS, CAN VIEW, CAN RUN, CAN EDIT, CAN MANAGE | |
| Legacy SQL editor queries | NO PERMISSIONS, CAN VIEW, CAN RUN, CAN EDIT, CAN MANAGE | differs: "Change SQL warehouse or data source" needs CAN MANAGE |
| Secret scopes | READ, WRITE, MANAGE | no NO PERMISSIONS column |
| Model serving endpoints | NO PERMISSIONS, CAN VIEW, CAN QUERY, CAN MANAGE | |
| SQL warehouses | NO PERMISSIONS, CAN VIEW, CAN MONITOR, CAN USE, IS OWNER, CAN MANAGE | column order as in docs |
| AI Search endpoints | NO PERMISSIONS, CAN CREATE, CAN USE, CAN MANAGE | |
| Databricks Apps (separate page, /dev-tools/databricks-apps/permissions) | CAN USE, CAN BUILD, CAN MANAGE (page lists CAN MANAGE, CAN USE, CAN BUILD; UI/CLI example offers CAN USE or CAN MANAGE) | not on the ACL page |

### B2. What each level allows (docs matrices; "x" = allowed; levels listed left to right as in B1)
Alerts: See in alert list, View alert and result, Manually trigger alert run, Subscribe to notifications: CAN RUN and CAN MANAGE. Edit alert, Modify permissions, Delete alert: CAN MANAGE only.

Compute:
| Ability | CAN VIEW | CAN ATTACH TO | CAN RESTART | CAN MANAGE |
|---|---|---|---|---|
| Attach notebook to compute | | x | x | x |
| View Spark UI | x | x | x | x |
| View compute metrics | x | x | x | x |
| Terminate compute | | | x | x |
| Start and restart compute | | | x | x |
| View driver logs | | | | x (see note) |
| Edit compute | | | | x |
| Attach library to compute | | | | x (see note) |
| Resize compute | | | | x |
| Modify permissions | | | | x |
Notes: "by default, Spark driver logs are viewable only by users with CAN MANAGE permission on job compute and all-purpose compute on dedicated or standard access mode"; override `spark.databricks.acl.needAdminPermissionToViewLogs false`. On legacy No isolation shared, CAN VIEW or CAN ATTACH TO users "can view the service account keys in the log4j file". If assigned-identity permissions are enforced on dedicated compute, "CAN MANAGE permission isn't enough to install libraries".

Dashboards (CAN VIEW/CAN READ, CAN RUN, CAN EDIT, CAN MANAGE): View dashboard/results/datasets, Interact with widgets, Refresh, Clone: all four. Edit dashboard, Publish dashboard snapshot: CAN EDIT, CAN MANAGE. Modify permissions, Delete dashboard: CAN MANAGE.

Jobs (CAN VIEW, CAN MANAGE RUN, CAN EDIT, IS OWNER, CAN MANAGE):
| Ability | CAN VIEW | CAN MANAGE RUN | CAN EDIT | IS OWNER | CAN MANAGE |
|---|---|---|---|---|---|
| View job details and settings; View results | x | x | x | x | x |
| View Spark UI, logs of a job run | | x | x | x | x |
| Run now / with different parameters; Cancel run | | x | x | x | x |
| Edit job settings | | | x | x | x |
| Delete job; Modify permissions | | | | x | x |
Per /jobs/privileges, the definitions: IS OWNER "The identity used for Run as by default. You can set the Run as user to override this."; CAN MANAGE "Can edit the job definition, including configuration, tasks, and permissions. Can pause and resume a schedule."; CAN EDIT (Beta) "Can edit job settings and tasks, but can't change the run-as identity, delete the job, or manage permissions. Available only for jobs in workspace folders."; CAN MANAGE RUN "Can trigger and cancel job runs."; CAN VIEW "Can view job run results, including details, history, and status." "Each permission includes the grants of permissions below it in the following table."

Pipelines (CAN VIEW, CAN RUN, CAN EDIT, CAN MANAGE, IS OWNER): View pipeline details/list, View Spark UI and driver logs: CAN VIEW and up. Start and stop a pipeline update, Stop pipeline clusters directly: CAN RUN and up. Edit pipeline settings: CAN EDIT and up. Delete the pipeline, Purge runs and experiments, Modify permissions: CAN MANAGE and IS OWNER. (/ldp/privileges: "Pipeline updates can be run by any user or service principal with CAN RUN, CAN EDIT, CAN MANAGE, or IS OWNER permissions." "To view the pipeline that backs a streaming table or materialized view, a non-admin user also needs the REFRESH privilege".)

Files (CAN VIEW*, CAN RUN, CAN EDIT, CAN MANAGE): Read file, Comment: all. Attach/detach, Run file interactively: CAN RUN and up. Edit file: CAN EDIT, CAN MANAGE. Modify permissions: CAN MANAGE.
Notebooks: View cells, Comment, Run using %run or notebook workflows: CAN VIEW and up. Attach/detach, Run commands: CAN RUN and up. Edit cells: CAN EDIT, CAN MANAGE. Modify permissions: CAN MANAGE.
Folders (CAN VIEW*, CAN EDIT, CAN RUN, CAN MANAGE): List objects in folder: all including NO PERMISSIONS. View objects: CAN VIEW and up. Clone and export items: CAN EDIT, CAN RUN, CAN MANAGE. Run objects in the folder: CAN RUN, CAN MANAGE. Create/import/delete items, Move and rename items, Modify permissions: CAN MANAGE.
Git folders (CAN READ, CAN RUN, CAN EDIT, CAN MANAGE): List assets in folder: all including NO PERMISSIONS. View assets, Clone and export: CAN READ and up. Run executable assets: CAN RUN and up. Edit and rename assets: CAN EDIT, CAN MANAGE. Create branch, Switch branch, Pull/push, Create/import/delete/move assets, Modify permissions: CAN MANAGE.
Queries (CAN VIEW, CAN RUN, CAN EDIT, CAN MANAGE): View own queries, See in query list, View query text, View query result: CAN VIEW and up. Refresh result, Include in dashboard, Change SQL warehouse or data source: CAN RUN and up. Edit query text: CAN EDIT, CAN MANAGE. Modify permissions, Delete query: CAN MANAGE.
SQL warehouses:
| Ability | CAN VIEW | CAN MONITOR | CAN USE | IS OWNER | CAN MANAGE |
|---|---|---|---|---|---|
| Start the warehouse | | x | x | x | x |
| View warehouse details | x | x | x | x | x |
| View warehouse queries | x | x | | x | x |
| Run queries | | x | x | x | x |
| View warehouse monitoring tab | x | x | | x | x |
| Stop / Delete / Edit / Modify permissions | | | | x | x |
Note: "To create a SQL warehouse, you must be a workspace admin or have unrestricted cluster creation permissions."
Instance pools: Attach cluster to pool: CAN ATTACH TO, CAN MANAGE. Delete pool, Edit pool, Modify permissions: CAN MANAGE.
Genie Agents: See in list, Ask questions, Provide response feedback, Upload files to a conversation: CAN VIEW, CAN RUN, CAN EDIT, CAN MANAGE. Add or edit instructions, sample questions, included tables: CAN EDIT, CAN MANAGE. Monitor a space, Modify permissions, Delete space, View other users' conversations: CAN MANAGE.
Genie Code chat: View chat thread: CAN VIEW, CAN MANAGE. Add prompts/edit, Make a copy, Rename, Delete, Modify permissions: CAN MANAGE.
Serving endpoints: Get endpoint, List endpoint: CAN VIEW and up. Query endpoint: CAN QUERY, CAN MANAGE. Update endpoint config, Delete endpoint, Modify permissions: CAN MANAGE.
Secret scopes: Read the scope, List secrets: READ, WRITE, MANAGE. Write to the scope: WRITE, MANAGE. Modify permissions: MANAGE. (/security/secrets/workspace-secret-scopes: "By default, scopes are created with MANAGE permission for the user who created the scope." "Permissions apply to the whole scope, not to individual secrets". "Granting permissions on a secret scope requires the Premium plan.")
MLflow notebook experiments: View notebook, Comment: CAN READ and up. Attach/detach, Run commands: CAN RUN and up. Edit notebook: CAN EDIT, CAN MANAGE. Modify permissions: CAN MANAGE.
MLflow workspace experiments: View experiment: CAN READ and up. Log runs, Edit experiment: CAN EDIT, CAN MANAGE. Delete experiment, Modify permissions: CAN MANAGE.
MLflow models (non-UC): View details/versions, Request transition: CAN READ and up. Add version, Update description, Add/edit tags: CAN EDIT and up. Transition between stages, Approve transition request: CAN MANAGE STAGING VERSIONS and up. Cancel transition request, Rename model, Modify permissions, Delete model: CAN MANAGE only.
Databricks Apps (/dev-tools/databricks-apps/permissions): CAN MANAGE "Can manage app settings and permissions, including the ability to edit and delete the app. Includes all CAN USE capabilities."; CAN USE "Can run and interact with the app but can't modify or manage it."; CAN BUILD "Can edit, deploy, start, stop, and delete the app, but can't change its permissions." "The creator of an app in the default App Space gets CAN BUILD." "Only users with CAN MANAGE permissions can assign or revoke permissions on an app." Org option "Anyone in my organization can use": "the All account users group receive CAN USE permissions". "Permissions don't control what data the app or its users can access."
AI Search endpoints, Lakebase, Feature tables: matrices on the ACL page (not repeated here).

### B3. Default permissions, creators, admins, users group
| Object | Default | URL |
|---|---|---|
| Any workspace object | Creator gets CAN MANAGE; workspace admins CAN MANAGE | ACL |
| Jobs | "The creator of the job is granted the IS OWNER permission"; "Workspace admins are granted the CAN MANAGE permission on the job." "The creator of the job is set for Run as." | /jobs/privileges |
| Pipelines | Creator is owner and run-as by default ("By default, the pipeline owner is also the run-as user"). Admins default CAN MANAGE not stated on the pipelines page. | /ldp/privileges |
| Apps | creator in default App Space gets CAN BUILD | /dev-tools/databricks-apps/permissions |
| Secret scopes | creator MANAGE; "Manage Principal: Creator or All workspace users" at creation (Premium for Creator) | /security/secrets/workspace-secret-scopes |
| Cluster policies | "By default, workspace admins have permissions on all policies. Non-admin users must be granted permissions on a policy to access it." "If a user has unrestricted cluster creation permissions, then they will also have access to the Unrestricted policy." Permission level names for policies (e.g. CAN USE): NOT FOUND on the policy page or ACL page. | /admin/clusters/policies |
| Folders | Workspace root and contents available to all users; Shared: all users full permissions; home folder private | /workspace/workspace-browser |
| Database instance, Lakebase | all workspace users inherit CAN CREATE | ACL |
| SQL warehouses | Creator/admin default level NOT FOUND (IS OWNER row exists; create page: "Workspace admins and users with CAN MANAGE privileges... Assign Can use to users who need to run queries") | /compute/sql-warehouse/create |
| "users" group default on notebooks, jobs, etc. | NOT FOUND | |

### B4. Who can change owner / permissions
- Jobs: "Only workspace admins can edit the job owner. Exactly one job owner must be assigned. Job owners can be users or service principals." "A group cannot be assigned the IS OWNER permission as an owner." (/jobs/privileges)
- Pipelines: "To change a pipeline's owner, you must be both a metastore admin and a workspace admin." Manage permissions: "You must have the CAN MANAGE or IS OWNER permission on the pipeline" (/ldp/privileges)
- Dashboards: "Only workspace admins can change ownership of a dashboard." (/dashboards/share/)
- Queries: "You must be a workspace admin to transfer ownership of a query. Service principals and groups cannot be assigned ownership of a query." (/sql/user/queries/)
- Alerts: "A workspace admin user can transfer ownership of an alert to a different user." (/sql/user/alerts/manage)
- Apps: only CAN MANAGE assigns permissions.

## C. Where the layers meet

### C1. Jobs: run as vs who can manage or run (/jobs/privileges, https://learn.microsoft.com/en-us/azure/databricks/jobs/privileges)
- Model: "Lakeflow Jobs use two sets of permissions: job privileges that control who can view, run, and manage a job, and Run as privileges that determine the identity a job uses to access data and other resources."
- "if user A creates a job, and sets the Run as user to user B, the job runs with user B's privileges. If user C runs the job, the job still runs with user B's privileges. This means that it is possible to give someone the ability to run a job to get information from datasets that they do not themselves have access to."
- Defaults: creator IS OWNER and Run as; admins CAN MANAGE. "Databricks recommends changing the Run as user to a service principal".
- Who may set run_as: "To change the Run as setting, you must have the CAN MANAGE or IS OWNER permission on the job." "You can set the Run as setting to yourself or any service principal in the workspace on which you have the Service Principal User entitlement." Admins: "By default, workspace admins can change the job owner or Run as configuration to any user or service principal in the workspace. Account admins can configure the RestrictWorkspaceAdmins setting to change this behavior."
- CAN EDIT (Beta) cannot change run-as identity.
- Group as run-as: account group assigned to the workspace; "Workspace-local groups cannot be used as a run-as identity, and neither can the broad built-in groups admins, users, and account users." Must be a member of the group or have Assume permission. API field `run_as.group_name`; bundle top-level run_as accepts only `user_name` or `service_principal_name`.
- Security consequence: "A user who edits a job's tasks changes the code that the job runs, and the job keeps running with the Run as user's privileges. These permissions therefore let a user run code as the Run as identity." "Only grant CAN EDIT, CAN MANAGE, or IS OWNER to users trusted to modify production code."
- "Jobs triggered through Run Now assume the permissions of the Run as user (the owner, by default) and not the user who issued Run Now." (note: ACL page's job note says "assume the permissions of the job owner and not the user who issued Run Now"; see Disagreements.)
- Evaluation: "Job privileges are evaluated when a user performs an action on that job... Run as privileges are evaluated during a job run." "Not all Run as privileges are verified at the beginning of a job run."
- Run-as identity is evaluated against UC assets, legacy table ACLs, "ACLs for compute, notebooks, queries, and other workspace assets", and Databricks secrets. The run-as principal needs read access to notebooks/files ("Granting yourself access is not enough").
- Exclusions: ACLs do not apply to "Notebook workflows that run modular or linked code" (use notebook permissions) or "Jobs submitted by API" (use notebook default permissions unless access_control_list is set). Dedicated compute assigned to another principal: "the task runs as the cluster-assigned principal instead."
- SQL tasks: "The file task is the only SQL task type to respect the Run as user fully." Query/alert sharing: "Run as owner: Runs of the scheduled SQL task always use the identity of the owner of the configured SQL asset. Run as viewer: Runs of the scheduled SQL task always use the identity set in the job Run as field."
- Notebook tasks via API: "the run output is visible to the API, even if the API user only has access to the job itself, not the notebook."

### C2. Pipelines run-as (/ldp/configure-pipeline "Set the run-as user"; /ldp/privileges)
- "Pipelines process updates using the identity of the run-as user. By default, the run-as user is the pipeline creator, but you can change it to another user, a service principal, or an account group."
- Who sets: "CAN_MANAGE permissions on the pipeline"; "CAN_USE role on the service principal (if setting run-as to a service principal)"; "Membership in the group, or Assume permission on the group (if setting run-as to a group)".
- Run-as needs: workspace access, "Can use permission on cluster policies used by the pipeline", compute creation, "Can read permission on all notebooks", UC: USE CATALOG, CREATE MATERIALIZED VIEW / CREATE TABLE + USE SCHEMA, MODIFY on existing tables, CREATE SCHEMA.
- "In Unity Catalog pipelines, the owner of tables published by the pipeline is updated to match the new run-as identity." "Future pipeline updates use the permissions and credentials of the new run-as identity."
- "Ownership and the run-as identity are separate settings." (pipeline owner vs run-as), but /ldp/privileges: "By default, the pipeline owner is also the run-as user".
- "By default, materialized views and streaming tables created by pipelines configured with Unity Catalog can only be queried by the pipeline owner."
- Same group restrictions as jobs (account group, not workspace-local, not admins/users/account users).

### C3. Dashboards: embedded vs viewer credentials (/dashboards/share/, https://learn.microsoft.com/en-us/azure/databricks/dashboards/share/)
Exact option names (UI): "Share data permissions (default)" and "Individual data permissions". Publisher credential field: "The Publisher Credential field shows the selected credential, which defaults to your user account. To publish using a service principal's credentials instead, click the kebab menu next to this option and select a service principal." API: `embed_credentials` (true/false) on POST /api/2.0/lakeview/dashboards/{id}/published; /dashboards/tutorials/dashboard-crud-api: "By default, embed_credentials is set to true."; "The publisher cannot embed different user's credentials." (/dashboards/tutorials/workspace-lakeview-api).
| | Share data permissions | Individual data permissions |
|---|---|---|
| Who runs queries | Publisher | Each viewer |
| Data access determined by | Publisher's permissions | Viewer's own permissions |
| Who can view | "Users and groups explicitly granted access. Users must be registered with the account, but do not require workspace access." | "Users explicitly granted dashboard access who have data permissions to the underlying data. Workspace membership is not required." |
| Compute | publisher's credentials | "Compute access is always granted by the publisher's credentials." |
| Quote | "Viewers run queries using the publisher's data permissions. This allows users to view the dashboard even if they do not have direct access to the underlying data. This might expose data to users who have not been granted direct access to it." | "Viewers run queries using their own credentials. Their data permissions determine what results they can see, and they must have access to the underlying data." |
- Draft dashboards: "For draft dashboards, the viewer's data permissions are always applied, even if the dashboard is published with shared data permissions."
- Service principal embedding via API: "viewers of the dashboard use the service principal's permissions to access data and compute resources. Users only need permissions to access the dashboard object itself. All dashboard queries run using the service principal's identity, so audit logs show the service principal as the query executor." (/dashboards/tutorials/dashboard-crud-api)
- Row filters: enforced per viewer only with Individual data permissions (see A2).
- Account users (no workspace): "They use the publisher's credentials to access compute resources"; cannot see data in workspace-bound catalogs. "Users who do not have access to the workspace are limited to CAN RUN permissions."
- What a viewer without table access sees under Individual data permissions: exact UI behavior NOT FOUND (docs say "they must have access to the underlying data").
- Embedding: "Shared data permission: ... the publisher's credentials determine access to the underlying data." "Individual data permissions: ... each viewer must have explicit access to the underlying data to view results." (/dashboards/embed)

### C4. SQL warehouse access vs table access
- Warehouse CAN USE lets users run queries on the warehouse (ACL); "Unity Catalog governs data access permissions on SQL warehouses for most assets." (/compute/sql-warehouse/). Table access is separate: "Neither approach grants access to data on its own" (filters) and UC privileges needed. Query "Run as viewer: ... The viewer must also have at least CAN USE permissions on the warehouse." (/sql/user/queries/)
- Genie: compute uses author-embedded credentials, so users need no warehouse permission (C5).
- Dashboards: compute always from publisher's credentials (C3).
- Alerts: run-as identity "must have permissions on the alert, the SQL warehouse, and the data that the query reads." (/sql/user/alerts/manage)
- Jobs/pipelines: SQL warehouse as task compute with run-as: jobs best practice says serverless and SQL warehouses always use UC.

### C5. Genie Agents (formerly Genie Spaces) (/genie-agents/set-up, https://learn.microsoft.com/en-us/azure/databricks/genie-agents/set-up)
- "Genie Agents were formerly known as Genie Spaces."
- "Your compute credentials are embedded into the Genie Agent to provide warehouse access for all users. Data access is always evaluated using each end user's own Unity Catalog permissions."
- "Genie Agents use two separate credentials. Compute access to the SQL warehouse uses the embedded credentials of the author who configured the warehouse, so end users do not need warehouse permissions. Data access is always evaluated as the end user's own Unity Catalog identity: users see only the data they are authorized to access, and each query is attributed to the end user in query history and the agent's monitoring page. Any question about data a user cannot access generates an empty response."
- User needs: "At least SELECT privileges on all of the Unity Catalog data objects used in the agent"; "At least CAN VIEW/CAN RUN permissions on the Genie Agent."
- Author needs: CAN USE on a pro or serverless warehouse; "At least CAN EDIT permissions on the Genie Agent. Genie Agent creators automatically have CAN MANAGE". Changing the warehouse needs CAN EDIT; "When you save a warehouse selection, your compute credentials are embedded".
- Share levels listed: "CAN MANAGE, CAN EDIT, CAN RUN, and CAN VIEW". Subagents (Beta): need CAN VIEW on each; "The agent skips subagents that a user can't view."

### C6. SQL queries and alerts
- Queries (/sql/user/queries/): sharing setting "Credentials": "Run as viewer: The viewer's credential is used to run the query. The viewer must also have at least CAN USE permissions on the warehouse." "Run as owner: In the new SQL editor, the owner's credential is used for legacy alerts and Lakeflow Jobs. The viewer's credential is always used to run the query. In the legacy SQL editor, the owner's credential is used to run the query." "a workspace admin can't edit a query when sharing setting credentials are set to Run as owner."
- Alerts (/sql/user/alerts/manage): "An alert runs its query as its run-as identity, which is either a user or a service principal. By default, an alert runs as the user who creates it. The run-as identity must have permissions on the alert, the SQL warehouse, and the data that the query reads." Change: "you need the CAN MANAGE permission on the alert. You can set the run-as identity to yourself, or to a service principal on which you have the Service Principal User role." API field `run_as` (include in update_mask).
- Owner of alert: whoever saves it; workspace admin can transfer.

### C7. Notebooks
- Scheduled notebook job (/notebooks/schedule-notebook-jobs) is a job, so it follows C1; run-as setting not discussed on that page. "Only the run-as user can restore a run's state, and only for notebook tasks."
- Interactive notebook execution identity/"run as" for notebooks outside jobs: NOT FOUND (notebook runs commands as the interacting user per CAN RUN abilities; no explicit run-as text found).
- "Notebook workflows... use the permissions of the notebook itself. If the notebook comes from Git, a new copy is created and its files inherit the permissions of the user who triggered the run." (/jobs/privileges)

### C8. Metric views, materialized views refresh identity
- Metric view materialization: "a materialization is pre-computed once using the owner's identity"; fails for RLS/CLM/ABAC sources. Managed via Lakeflow pipeline; "To view the pipeline, you must be the metric view owner or have the MANAGE privilege on the metric view." (/metric-views/materialization)
- Standalone MV: "The user who creates a materialized view is the materialized view owner." "The owner, and any user who has been granted both the SELECT and REFRESH privileges on the table, can refresh the materialized view." (/views/materialized)

## Disagreements
1. ABAC on MV/ST refresh by pipeline owner.
   - https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/abac/requirements : "To avoid this, add the pipeline owner or run-as identity to the EXCEPT clause of ABAC policies associated with all the tables being read during the pipeline refresh."
   - https://learn.microsoft.com/en-us/azure/databricks/release-notes/product/2026/august ("Refresh materialized views and streaming tables without exempting the pipeline owner from ABAC policies"): "Previously, refreshing a materialized view or streaming table managed by a pipeline required the pipeline owner or run-as identity to be exempt from any applicable ABAC policy. That limitation has been removed." The same release note still advises the EXCEPT clause for the data-contents concern. Treat as unclear which still applies.
2. Who the job runs as on Run Now.
   - https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (Job ACLs note): "Jobs triggered through Run Now assume the permissions of the job owner and not the user who issued Run Now."
   - https://learn.microsoft.com/en-us/azure/databricks/jobs/privileges : "Jobs triggered through Run Now assume the permissions of the Run as user (the owner, by default) and not the user who issued Run Now." The jobs page is the more precise one (run-as, not owner).
3. Workspace-level row filter wording on views: row filters page says "You cannot apply row-level security or column masks to a view." while ABAC pages say ABAC row filter/column mask policies can apply to views (Beta). https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/filters-and-masks/ vs https://learn.microsoft.com/en-us/azure/databricks/data-governance/unity-catalog/abac/requirements . Likely scope difference (table-level vs ABAC), not a true conflict.
4. Job owner change vs run-as change: "Only workspace admins can edit the job owner" (jobs/privileges) while run-as can be changed by CAN MANAGE or IS OWNER (same page). Consistent but easy to confuse.
5. Naming: ACL page and set-up page call the object "Genie Agent"; "Genie Spaces" is the former name. Dashboard ACL header "CAN VIEW/CAN READ" differs in UI vs API.

## Open questions (NOT FOUND in fetched pages)
- Release status (GA vs Beta label) for table-level row filters/column masks and for ABAC row filter/column mask policies on tables: no label on pages.
- Release status for workspace bindings (catalogs, storage credentials, external locations): no label on pages. Service credential binding page not fetched.
- Cluster policy permission level names (CAN USE) in docs ACL page: not listed there.
- "CAN BIND" permission: not found on the ACL page or Apps page.
- Default permissions of the "users" group on notebooks/jobs/warehouses/pipelines; default admin permission on pipelines and SQL warehouses.
- Full list of object types that inherit from folders (only alerts, dashboards, Genie Agents, jobs/pipelines in folders (Beta), plus general statement).
- Exact UI result for a dashboard viewer without table access under Individual data permissions.
- Dashboards owner identity when publisher leaves, and what a dashboard viewer sees with embedded credentials revoked.
- Interactive notebook "run as" behavior outside jobs.
- Table-level row filter/column mask effect on metric views at query time (only materialization restriction found); ABAC on metric views: "not supported".
- Pipeline CAN VIEW/CAN RUN etc. definitions beyond the ACL matrix (matrix found).
- Model serving endpoint run-as / "on behalf of" identity: not fetched.
- Databricks Apps app authorization (service principal) vs user authorization details: only summary on permissions page (/dev-tools/databricks-apps/auth fetched but not mined).

## Pages fetched (all 200 OK)
/security/auth/access-control/, /data-governance/unity-catalog/filters-and-masks/ and /manually-apply, /data-governance/unity-catalog/abac/ (index, policies, requirements, abac-vs-rls-cm, core-concepts, policy-evaluation, deny-policies, grant-policies, metastore-policies), /catalogs/binding, /connect/unity-catalog/cloud-storage/manage-storage-credentials, manage-external-locations, /jobs/privileges, /jobs/workspace-folders, /ldp/privileges, /ldp/configure-pipeline, /ldp/unity-catalog, /views/materialized, /metric-views/ and /materialization, /dashboards/share/, /dashboards/manage, /dashboards/embed, /dashboards/tutorials/dashboard-crud-api, /dashboards/tutorials/workspace-lakeview-api, /ai-bi/admin, /genie-agents/, /genie-agents/set-up, /sql/user/alerts/manage, /sql/user/queries/, /compute/sql-warehouse/create, /admin/clusters/policies, /dev-tools/databricks-apps/permissions, /security/secrets/workspace-secret-scopes, /workspace/workspace-browser, /notebooks/schedule-notebook-jobs, release-notes/product/2026/{june..november}.
