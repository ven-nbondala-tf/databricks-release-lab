#!/usr/bin/env python3
"""Revoke the screenshot grants and delete the temporary service principal, group and job.

    python tests/shots_cleanup.py"""
import json
import os

import lab
from lab import CAT, SCH, admin, api

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".shots.json")
s = json.load(open(path))
T = f"{CAT}.{SCH}.sales"
P = f"`{s['app_id']}`"
for g in (f"SELECT ON TABLE {T}", f"USE SCHEMA ON SCHEMA {CAT}.{SCH}", f"USE CATALOG ON CATALOG {CAT}"):
    print("REVOKE", g.split(" ON ")[0], admin(f"REVOKE {g} FROM {P}")[:2])
if s.get("job_id"):
    print("job deleted:", api("POST", "/api/2.2/jobs/delete", {"job_id": s["job_id"]})[0])
if s.get("group_id"):
    print("group deleted:", api("DELETE", f"/api/2.0/preview/scim/v2/Groups/{s['group_id']}")[0])
print("service principal deleted:", api("DELETE", f"/api/2.0/preview/scim/v2/ServicePrincipals/{s['sp_id']}")[0])
os.remove(path)
