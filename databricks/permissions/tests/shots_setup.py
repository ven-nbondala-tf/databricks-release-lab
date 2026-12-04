#!/usr/bin/env python3
"""Temporary objects for the workspace screenshots: a service principal with grants on the demo objects, a test group and a job.
Writes tests/.shots.json (ignored by git) so shots_cleanup.py can remove everything.

    python tests/shots_setup.py"""
import json
import os

import lab
from lab import CAT, SCH, admin, api

T = f"{CAT}.{SCH}.sales"
sp = lab.create_sp("analysts-test-sp", ("workspace-access", "databricks-sql-access"))
state = {"sp_id": sp["id"], "app_id": sp["app_id"]}
for g in (f"USE CATALOG ON CATALOG {CAT}", f"USE SCHEMA ON SCHEMA {CAT}.{SCH}", f"SELECT ON TABLE {T}"):
    print("GRANT", g.split(" ON ")[0], admin(f"GRANT {g} TO `{sp['app_id']}`")[:2])
print("warehouse CAN_USE for the test service principal:", lab.warehouse_acl(sp))
st, grp = api("POST", "/api/2.0/preview/scim/v2/Groups", {"displayName": "analysts-test", "schemas": ["urn:ietf:params:scim:schemas:core:2.0:Group"], "members": [{"value": sp["id"]}]})
print("group:", st)
state["group_id"] = grp.get("id")
st, job = api("POST", "/api/2.2/jobs/create", {"name": "perm-demo-job", "tasks": [{"task_key": "read_sales", "notebook_task": {"notebook_path": "/Workspace/Shared/perm_demo_job", "source": "WORKSPACE"}}]})
print("job:", st)
state["job_id"] = job.get("job_id")
if state["job_id"]:
    print("CAN_VIEW for the test service principal on the job:", api("PATCH", f"/api/2.0/permissions/jobs/{state['job_id']}", {"access_control_list": [{"service_principal_name": sp["app_id"], "permission_level": "CAN_VIEW"}]})[0])
json.dump(state, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".shots.json"), "w"))
print("job id and ids saved (ignored by git)")
