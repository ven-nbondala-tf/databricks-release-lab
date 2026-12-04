# ACL levels per object type (from the Azure Databricks ACL page)

Source: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (page "Last updated on 2026-12-01", fetched 2026-12-03 with curl). Levels are in the column order of each matrix, lowest to highest. Every matrix also has a `NO PERMISSIONS` column first, except Secret ACLs.

General statements on the page (apply to all object types):
- Workspace admins have `CAN MANAGE` on all objects in their workspace. Users automatically have `CAN MANAGE` on objects they create.
- Folder inheritance: "Objects in a folder inherit all permissions settings of that folder. For example, a user that has the CAN RUN permission on a folder has CAN RUN permission on the alerts in that folder."
- A user granted access to an object inside a folder can see the parent folder's name even with no permission on the folder, but cannot see other objects in it.
- Note: "In an upcoming release, account group membership also affects workspace object permissions. Members inherit permissions on workspace objects, such as jobs, notebooks, and folders, from all account groups of which they are a member, regardless of whether those groups are assigned to the workspace."

## Jobs

| Level | What it allows |
|---|---|
| `CAN VIEW` | View job details and settings; view results |
| `CAN MANAGE RUN` | Adds: view Spark UI and logs of a job run; run now; run now with different parameters; cancel run |
| `CAN EDIT` | Adds: edit job settings |
| `IS OWNER` | Adds: delete job; modify permissions |
| `CAN MANAGE` | Same abilities as `IS OWNER` in the matrix |

- Release status: `CAN EDIT` is "in Beta. It's available only for jobs in workspace folders, when the Jobs & Pipelines in folders preview is enabled. Users with CAN EDIT can edit job settings, except the run-as identity."
- Naming footnote: NOT FOUND.
- Folder inheritance: general statement above only; nothing job-specific.
- Notes: the creator of a job has `IS OWNER` by default; a job cannot have more than one owner; a group cannot be assigned `Is Owner`; jobs triggered through Run Now assume the permissions of the job owner, not the user who issued Run Now. Job ACLs do not apply to notebook workflows (use the notebook's own permissions) or jobs submitted by API (use the notebook's default permissions unless `access_control_list` is set).
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Job ACLs")

## SQL warehouses

| Level | What it allows |
|---|---|
| `CAN VIEW` | View warehouse details; view warehouse queries; view warehouse monitoring tab |
| `CAN MONITOR` | Adds: start the warehouse; run queries (also has view details, queries, monitoring tab) |
| `CAN USE` | Start the warehouse; view warehouse details; run queries. No "view warehouse queries" and no "view monitoring tab" in the matrix |
| `IS OWNER` | Adds: stop the warehouse; delete the warehouse; edit the warehouse; modify permissions (also view queries and monitoring tab) |
| `CAN MANAGE` | Same abilities as `IS OWNER` in the matrix |

- Release status: NOT FOUND.
- Naming footnote: NOT FOUND.
- Folder inheritance: nothing warehouse-specific.
- Note: "To create a SQL warehouse, you must be a workspace admin or have unrestricted cluster creation permissions." The table covers existing warehouses.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "SQL warehouse ACLs")

## Dashboards

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | View dashboard, results and datasets; interact with widgets; refresh the dashboard; clone dashboard |
| `CAN RUN` | Same abilities as `CAN VIEW` in the matrix |
| `CAN EDIT` | Adds: edit dashboard; publish dashboard snapshot |
| `CAN MANAGE` | Adds: modify permissions; delete dashboard |

- Release status: NOT FOUND.
- Naming footnote: "The workspace UI refers to view-only access as CAN VIEW, while the Permissions API uses CAN READ to represent the same level of access." (column header is `CAN VIEW/CAN READ*`)
- Folder inheritance: nothing dashboard-specific.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Dashboard ACLs")

## Genie Agents

| Level | What it allows |
|---|---|
| `CAN VIEW` | See in Genie Agent list; ask questions; provide response feedback; upload files to a conversation |
| `CAN RUN` | Same abilities as `CAN VIEW` ("For a Genie Agent, CAN VIEW and CAN RUN grant the same abilities.") |
| `CAN EDIT` | Adds: add or edit instructions; add or edit sample questions; add or remove included tables |
| `CAN MANAGE` | Adds: monitor a space; modify permissions; delete space; view other users' conversations |

- Release status: NOT FOUND.
- Naming footnote: NOT FOUND (the page heading is "Genie Agent ACLs"; rows still say "space").
- Folder inheritance: NOT FOUND.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Genie Agent ACLs")

## Notebooks

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | View cells; comment; run using %run or notebook workflows |
| `CAN RUN` | Adds: attach and detach notebooks; run commands |
| `CAN EDIT` | Adds: edit cells |
| `CAN MANAGE` | Adds: modify permissions |

- Release status: NOT FOUND.
- Naming footnote: "The workspace UI refers to view-only access as CAN VIEW, while the Permissions API uses CAN READ to represent the same level of access."
- Folder inheritance: general statement only (see top); the page's own example shows `CAN VIEW` on notebook `test1.py` in folder `Workflows` lets the user see the folder name only.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Notebook ACLs")

## Files

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | Read file; comment |
| `CAN RUN` | Adds: attach and detach file; run file interactively |
| `CAN EDIT` | Adds: edit file |
| `CAN MANAGE` | Adds: modify permissions |

- Release status: NOT FOUND.
- Naming footnote: same CAN VIEW / CAN READ footnote as Notebooks.
- Folder inheritance: general statement only.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "File ACLs")

## Folders

Note the column order on the page: `CAN EDIT` comes before `CAN RUN`.

| Level | What it allows |
|---|---|
| `CAN VIEW` (API: `CAN READ`) | View objects in folder (listing objects is allowed even with `NO PERMISSIONS`) |
| `CAN EDIT` | Adds: clone and export items |
| `CAN RUN` | Same abilities as `CAN EDIT` plus: run objects in the folder |
| `CAN MANAGE` | Adds: create, import, and delete items; move and rename items; modify permissions |

- Release status: NOT FOUND.
- Naming footnote: same CAN VIEW / CAN READ footnote.
- Folder inheritance: yes, see top ("Manage access control lists with folders"). Also the page has a separate "Git folder ACLs" table (levels `CAN READ`, `CAN RUN`, `CAN EDIT`, `CAN MANAGE`), not requested.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Folder ACLs")

## Compute

| Level | What it allows |
|---|---|
| `CAN VIEW` | View Spark UI; view compute metrics |
| `CAN ATTACH TO` | Adds: attach notebook to compute |
| `CAN RESTART` | Adds: terminate compute; start and restart compute |
| `CAN MANAGE` | Adds: view driver logs (see note); edit compute; attach library to compute (see note); resize compute; modify permissions |

- Release status: "CAN VIEW is in Beta. To use CAN VIEW, the Can view compute permission workspace preview must be enabled. Workspace admins can manage this preview from the Previews page."
- Naming footnote: NOT FOUND.
- Folder inheritance: NOT FOUND.
- Notes: on legacy "No isolation shared" access mode, users with `CAN VIEW` or `CAN ATTACH TO` can view service account keys in the log4j file. Driver logs are viewable by default only with `CAN MANAGE`; setting `spark.databricks.acl.needAdminPermissionToViewLogs false` lets `CAN ATTACH TO` / `CAN RESTART` view them. With assigned-identity permissions on dedicated compute, `CAN MANAGE` is not enough to install libraries.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Compute ACLs")

## Lakeflow pipelines

| Level | What it allows |
|---|---|
| `CAN VIEW` | View pipeline details and list pipeline; view Spark UI and driver logs |
| `CAN RUN` | Adds: start and stop a pipeline update; stop pipeline clusters directly |
| `CAN EDIT` | Adds: edit pipeline settings |
| `CAN MANAGE` | Adds: delete the pipeline; purge runs and experiments; modify permissions |
| `IS OWNER` | Same abilities as `CAN MANAGE` in the matrix |

- Release status: "CAN EDIT is in Beta. It's available only for pipelines in workspace folders, when the Jobs & Pipelines in folders preview is enabled. Users with CAN EDIT can edit pipeline settings, except the run-as identity."
- Naming footnote: NOT FOUND.
- Folder inheritance: only via the Beta folder sharing note above; nothing else.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Lakeflow pipelines ACLs")

## Queries

| Level | What it allows |
|---|---|
| `CAN VIEW` | View own queries; see in query list; view query text; view query result |
| `CAN RUN` | Adds: refresh query result (or choose different parameters); include the query in a dashboard; change SQL warehouse or data source |
| `CAN EDIT` | Adds: edit query text |
| `CAN MANAGE` | Adds: modify permissions; delete query |

- Release status: NOT FOUND.
- Naming footnote: NOT FOUND.
- Folder inheritance: NOT FOUND.
- Separate "Legacy SQL editor query ACLs" table exists with the same levels; there "Change SQL warehouse or data source" is at `CAN MANAGE` only, and `CAN RUN` adds refresh result and include in dashboard.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Query ACLs")

## Alerts

| Level | What it allows |
|---|---|
| `CAN RUN` | See in alert list; view alert and result; manually trigger alert run; subscribe to notifications |
| `CAN MANAGE` | Adds: edit alert; modify permissions; delete alert |

- Release status: NOT FOUND.
- Naming footnote: NOT FOUND.
- Folder inheritance: the page's own folder example uses alerts: `CAN RUN` on a folder gives `CAN RUN` on the alerts in that folder.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Alerts ACLs")

## Secret scopes

The ACL page has a "Secret ACLs" table; the matrix has no `NO PERMISSIONS` column.

| Level | What it allows |
|---|---|
| `READ` | Read the secret scope; list secrets in the scope |
| `WRITE` | Adds: write to the secret scope |
| `MANAGE` | Adds: modify permissions |

- Release status: NOT FOUND on the ACL page. The secrets overview page (https://learn.microsoft.com/en-us/azure/databricks/security/secrets/) labels "Azure Key Vault-backed secret in Unity Catalog" as (Beta); that is a different secret type, not these ACL levels. That page has no ACL level table.
- Naming footnote: NOT FOUND.
- Folder inheritance: NOT FOUND.
- URL: https://learn.microsoft.com/en-us/azure/databricks/security/auth/access-control/ (section "Secret ACLs")

## Verbatim ability rows (matrix rows, with column order)

### Job ACLs

Columns: NO PERMISSIONS | CAN VIEW | CAN MANAGE RUN | CAN EDIT | IS OWNER | CAN MANAGE

| Ability | CAN VIEW | CAN MANAGE RUN | CAN EDIT | IS OWNER | CAN MANAGE |
|---|---|---|---|---|---|
| View job details and settings | yes | yes | yes | yes | yes |
| View results | yes | yes | yes | yes | yes |
| View Spark UI, logs of a job run | no | yes | yes | yes | yes |
| Run now | no | yes | yes | yes | yes |
| Run now with different parameters | no | yes | yes | yes | yes |
| Cancel run | no | yes | yes | yes | yes |
| Edit job settings | no | no | yes | yes | yes |
| Delete job | no | no | no | yes | yes |
| Modify permissions | no | no | no | yes | yes |

(`NO PERMISSIONS` has no checks in any row.)

### SQL warehouse ACLs

Columns: NO PERMISSIONS | CAN VIEW | CAN MONITOR | CAN USE | IS OWNER | CAN MANAGE

| Ability | CAN VIEW | CAN MONITOR | CAN USE | IS OWNER | CAN MANAGE |
|---|---|---|---|---|---|
| Start the warehouse | no | yes | yes | yes | yes |
| View warehouse details | yes | yes | yes | yes | yes |
| View warehouse queries | yes | yes | no | yes | yes |
| Run queries | no | yes | yes | yes | yes |
| View warehouse monitoring tab | yes | yes | no | yes | yes |
| Stop the warehouse | no | no | no | yes | yes |
| Delete the warehouse | no | no | no | yes | yes |
| Edit the warehouse | no | no | no | yes | yes |
| Modify permissions | no | no | no | yes | yes |

(`NO PERMISSIONS` has no checks in any row.)
