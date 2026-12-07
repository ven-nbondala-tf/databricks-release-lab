#!/usr/bin/env python3
"""Tests 3 (BROWSE through the API), 4 (group owner), 5 and 6 (jobs), 7 (workspace admin), 9 (row filter and column mask).

    python tests/run_more.py

Uses test service principals and a test group. Everything is revoked, deleted or dropped in the finally block."""
import base64
import json
import time

import common as c
import lab
from lab import CAT, SCH, admin, api, show

T = f"{CAT}.{SCH}.sales"
Q = f"SELECT region, SUM(amount) AS amount FROM {T} GROUP BY region ORDER BY region"
NB = "/Workspace/Shared/perm_demo_job"
created = {"sps": [], "grants": [], "job": None, "group": None, "admin_member": None}


def grant(stmt_grant, stmt_revoke):
    admin(stmt_grant)
    created["grants"].append(stmt_revoke)


def new_sp(name, ents):
    sp = lab.create_sp(name, ents)
    created["sps"].append(sp)
    return sp


try:
    admin(f"CREATE SCHEMA IF NOT EXISTS {CAT}.{SCH}")
    admin(f"CREATE TABLE IF NOT EXISTS {T} (region STRING, product STRING, amount DECIMAL(10,2))")
    admin(f"INSERT OVERWRITE {T} VALUES ('North','Laptop',900),('North','Phone',500),('South','Laptop',950),('South','Phone',450),('East','Tablet',300),('West','Monitor',250)")

    print("== Warehouse access control list (is there a default CAN_USE for everyone?)")
    st, acl = api("GET", f"/api/2.0/permissions/warehouses/{c.WAREHOUSE}")
    for e in acl.get("access_control_list", []):
        who = e.get("group_name") or ("<user>" if e.get("user_name") else "<service principal>")
        print("  ", who, [p["permission_level"] for p in e.get("all_permissions", [])])

    print("\n== Test 3b: BROWSE through the REST API (names visible, data not)")
    s1 = new_sp("perm-test-browse", ("workspace-access", "databricks-sql-access")); lab.secret_token(s1); lab.warehouse_acl(s1)
    grant(f"GRANT BROWSE ON CATALOG {CAT} TO `{s1['app_id']}`", f"REVOKE BROWSE ON CATALOG {CAT} FROM `{s1['app_id']}`")
    time.sleep(5)
    st, r = api("GET", f"/api/2.1/unity-catalog/tables?catalog_name={CAT}&schema_name={SCH}", token=s1["token"])
    print("   list tables without include_browse: HTTP", st, c.mask(json.dumps(r))[:170] if st != 200 else "")
    st, r = api("GET", f"/api/2.1/unity-catalog/tables?catalog_name={CAT}&schema_name={SCH}&include_browse=true", token=s1["token"])
    print("   list tables with include_browse=true: HTTP", st, "names:", sorted(t["name"] for t in r.get("tables", [])) if st == 200 else c.mask(json.dumps(r))[:200])
    st, r = api("GET", f"/api/2.1/unity-catalog/tables/{T}?include_browse=true", token=s1["token"])
    print("   get one table with include_browse=true: HTTP", st, "columns shown:", len(r.get("columns", [])) if st == 200 else c.mask(json.dumps(r))[:200], "| browse_only:", r.get("browse_only"))
    admin(f"GRANT USE CATALOG ON CATALOG {CAT} TO `{s1['app_id']}`"); created["grants"].append(f"REVOKE USE CATALOG ON CATALOG {CAT} FROM `{s1['app_id']}`")
    admin(f"GRANT USE SCHEMA ON SCHEMA {CAT}.{SCH} TO `{s1['app_id']}`"); created["grants"].append(f"REVOKE USE SCHEMA ON SCHEMA {CAT}.{SCH} FROM `{s1['app_id']}`")
    show("3c BROWSE plus USE CATALOG and USE SCHEMA, no SELECT", lab.sql_as(s1, Q))

    print("\n== Test 4b: a group as owner (workspace-local group via SCIM)")
    st, g = api("POST", "/api/2.0/preview/scim/v2/Groups", {"displayName": "perm-test-group", "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"],
                                                            "members": [{"value": s1["id"]}]})
    print("   create group: HTTP", st, c.mask(json.dumps(g))[:200] if st >= 300 else "ok")
    if st < 300:
        created["group"] = g["id"]
        print("   GRANT SELECT to the group:", admin(f"GRANT SELECT ON TABLE {T} TO `perm-test-group`")[:2])
        created["grants"].append(f"REVOKE SELECT ON TABLE {T} FROM `perm-test-group`")
        print("   owner to the group:", admin(f"ALTER TABLE {CAT}.{SCH}.created_later OWNER TO `perm-test-group`")[:2])

    print("\n== Test 5 and 6: jobs. The run-as identity decides what the job can read")
    src = "# Databricks notebook source\nrows = spark.sql('SELECT COUNT(*) AS n FROM " + T + "').collect()\nprint(rows)\n"
    print("   import notebook:", api("POST", "/api/2.0/workspace/import", {"path": NB, "language": "PYTHON", "format": "SOURCE", "overwrite": True,
                                                                           "content": base64.b64encode(src.encode()).decode()})[0])
    runas = new_sp("perm-test-runas", ("workspace-access",))
    grant(f"GRANT USE CATALOG ON CATALOG {CAT} TO `{runas['app_id']}`", f"REVOKE USE CATALOG ON CATALOG {CAT} FROM `{runas['app_id']}`")
    grant(f"GRANT USE SCHEMA ON SCHEMA {CAT}.{SCH} TO `{runas['app_id']}`", f"REVOKE USE SCHEMA ON SCHEMA {CAT}.{SCH} FROM `{runas['app_id']}`")
    lab.secret_token(runas)
    # The service principal creates the job itself, so it is the job's run-as identity. The person who starts it is a different identity.
    st, job = api("POST", "/api/2.2/jobs/create", {"name": "perm-test-job",
                                                  "tasks": [{"task_key": "read_sales", "notebook_task": {"notebook_path": NB, "source": "WORKSPACE"}}]}, token=runas["token"])
    print("   the service principal creates the job (it becomes the run-as identity): HTTP", st, c.mask(json.dumps(job))[:300] if st >= 300 else "ok")
    if st < 300:
        created["job"] = job["job_id"]

        def run(label):
            st, r = api("POST", "/api/2.2/jobs/run-now", {"job_id": created["job"]})
            rid = r.get("run_id")
            state = {}
            for _ in range(60):
                time.sleep(10)
                state = api("GET", f"/api/2.2/jobs/runs/get?run_id={rid}")[1].get("state", {})
                if state.get("life_cycle_state") in ("TERMINATED", "INTERNAL_ERROR", "SKIPPED"):
                    break
            run_info = api("GET", f"/api/2.2/jobs/runs/get?run_id={rid}")[1]
            tid = run_info["tasks"][0]["run_id"] if run_info.get("tasks") else rid
            out = api("GET", f"/api/2.2/jobs/runs/get-output?run_id={tid}")[1]
            print(f"   {label}: {state.get('result_state')} / {state.get('state_message', '')[:200]}")
            if out.get("error"):
                print("      error:", c.mask(out["error"])[:700])
            if out.get("error_trace"):
                tr = out["error_trace"]
                i = tr.find("INSUFFICIENT_PERMISSIONS")
                print("      trace:", c.mask(tr[i:i + 300].replace("\n", " ")) if i >= 0 else c.mask(tr[:200].replace("\n", " ")))
        print("   the person who starts the job can read the table:", admin(f"SELECT COUNT(*) FROM {T}")[0])
        run("5a run now by the owner, run-as lacks SELECT")
        grant(f"GRANT SELECT ON TABLE {T} TO `{runas['app_id']}`", f"REVOKE SELECT ON TABLE {T} FROM `{runas['app_id']}`")
        run("5b run now, run-as has SELECT")
        viewer = new_sp("perm-test-canview", ("workspace-access",)); lab.secret_token(viewer)
        print("   give the viewer CAN_VIEW on the job:", api("PATCH", f"/api/2.0/permissions/jobs/{created['job']}", {"access_control_list": [{"service_principal_name": viewer["app_id"], "permission_level": "CAN_VIEW"}]})[0])
        st, r = api("POST", "/api/2.2/jobs/run-now", {"job_id": created["job"]}, token=viewer["token"])
        print("   6 CAN_VIEW tries to run the job: HTTP", st, c.mask(json.dumps(r))[:400])
        st, r = api("GET", f"/api/2.2/jobs/get?job_id={created['job']}", token=viewer["token"])
        print("   6 CAN_VIEW reads the job settings: HTTP", st, "name:", r.get("settings", {}).get("name"))

    print("\n== Test 7: a workspace admin without SELECT on the table")
    adm = new_sp("perm-test-admin", ("workspace-access", "databricks-sql-access"))
    st, gs = api("GET", "/api/2.0/preview/scim/v2/Groups?filter=displayName+eq+admins")
    gid = gs["Resources"][0]["id"]
    print("   add to the admins group:", api("PATCH", f"/api/2.0/preview/scim/v2/Groups/{gid}", {"schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
                                                                                              "Operations": [{"op": "add", "value": {"members": [{"value": adm["id"]}]}}]})[0])
    created["admin_member"] = (gid, adm["id"])
    lab.secret_token(adm); time.sleep(5)
    lab.warehouse_acl(adm)
    show("7a workspace admin, no Unity Catalog privileges at all", lab.sql_as(adm, Q))
    grant(f"GRANT USE CATALOG ON CATALOG {CAT} TO `{adm['app_id']}`", f"REVOKE USE CATALOG ON CATALOG {CAT} FROM `{adm['app_id']}`")
    grant(f"GRANT USE SCHEMA ON SCHEMA {CAT}.{SCH} TO `{adm['app_id']}`", f"REVOKE USE SCHEMA ON SCHEMA {CAT}.{SCH} FROM `{adm['app_id']}`")
    show("7b workspace admin with USE CATALOG and USE SCHEMA, no SELECT", lab.sql_as(adm, Q))
    show("7c workspace admin grants itself SELECT", lab.sql_as(adm, f"GRANT SELECT ON TABLE {T} TO `{adm['app_id']}`"))

    print("\n== Test 9: row filter and column mask")
    admin(f"CREATE OR REPLACE FUNCTION {CAT}.{SCH}.north_only(region STRING) RETURN region = 'North'")
    admin(f"CREATE OR REPLACE FUNCTION {CAT}.{SCH}.mask_amount(amount DECIMAL(10,2)) RETURN CASE WHEN current_user() LIKE '%@%' THEN amount ELSE NULL END")
    admin(f"CREATE OR REPLACE TABLE {CAT}.{SCH}.sales_protected AS SELECT * FROM {T}")
    print("   set row filter:", admin(f"ALTER TABLE {CAT}.{SCH}.sales_protected SET ROW FILTER {CAT}.{SCH}.north_only ON (region)")[:2])
    print("   set column mask:", admin(f"ALTER TABLE {CAT}.{SCH}.sales_protected ALTER COLUMN amount SET MASK {CAT}.{SCH}.mask_amount")[:2])
    s9 = new_sp("perm-test-mask", ("workspace-access", "databricks-sql-access")); lab.secret_token(s9); lab.warehouse_acl(s9)
    for g in (f"USE CATALOG ON CATALOG {CAT}", f"USE SCHEMA ON SCHEMA {CAT}.{SCH}", f"SELECT ON TABLE {CAT}.{SCH}.sales_protected"):
        grant(f"GRANT {g} TO `{s9['app_id']}`", f"REVOKE {g} FROM `{s9['app_id']}`")
    time.sleep(5)
    q9 = f"SELECT region, product, amount FROM {CAT}.{SCH}.sales_protected ORDER BY region, product"
    res = lab.sql_as(s9, q9)
    show("9a service principal with SELECT only", res)
    print("   rows the service principal sees:", res[3])
    st, cols, rows, err = c.sql(q9)
    print("   rows the owner sees (all 6 rows, amounts visible):", len(rows), [r[2] for r in rows][:3])
finally:
    print("\n== Cleanup")
    for g in reversed(created["grants"]):
        admin(g)
    print("   grants revoked:", len(created["grants"]))
    if created["admin_member"]:
        gid, mid = created["admin_member"]
        print("   removed from admins:", api("PATCH", f"/api/2.0/preview/scim/v2/Groups/{gid}", {"schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
                                                                                              "Operations": [{"op": "remove", "path": f'members[value eq "{mid}"]'}]})[0])
    if created["job"]:
        print("   job deleted:", api("POST", "/api/2.2/jobs/delete", {"job_id": created["job"]})[0])
    if created["group"]:
        print("   group deleted:", api("DELETE", f"/api/2.0/preview/scim/v2/Groups/{created['group']}")[0])
    print("   notebook deleted:", api("POST", "/api/2.0/workspace/delete", {"path": NB})[0])
    for sp in created["sps"]:
        print("   service principal deleted:", sp["name"], lab.delete_sp(sp))
