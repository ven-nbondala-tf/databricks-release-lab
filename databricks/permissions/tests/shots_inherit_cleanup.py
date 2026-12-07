#!/usr/bin/env python3
"""Revoke the temporary schema grant, delete the service principal and re-read the grants."""
import json
import os

import lab
from lab import CAT, SCH, admin, api

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".inherit.json")
s = json.load(open(path))
print("revoke:", admin(f"REVOKE SELECT ON SCHEMA {CAT}.{SCH} FROM `{s['app_id']}`")[:2])
print("service principal deleted:", api("DELETE", f"/api/2.0/preview/scim/v2/ServicePrincipals/{s['sp_id']}")[0])
os.remove(path)
print("grants on the schema now:", len(admin(f"SHOW GRANTS ON SCHEMA {CAT}.{SCH}")[2]))
print("grants on the table now:", len(admin(f"SHOW GRANTS ON TABLE {CAT}.{SCH}.sales")[2]))
print("grants on the catalog now:", len(admin(f"SHOW GRANTS ON CATALOG {CAT}")[2]), "(5 before)")
st, r = api("GET", "/api/2.0/preview/scim/v2/ServicePrincipals?filter=displayName+sw+inherit-demo"); print("leftover service principals:", r.get("totalResults"))
