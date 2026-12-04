#!/usr/bin/env python3
"""Temporary SELECT grant on the demo schema for one screenshot of an inherited grant on a table's Permissions tab.
Writes tests/.inherit.json (ignored by git). Revoke with shots_inherit_cleanup.py."""
import json
import os

import lab
from lab import CAT, SCH, admin

sp = lab.create_sp("inherit-demo-sp", ("workspace-access",))
print("grant SELECT on the schema:", admin(f"GRANT SELECT ON SCHEMA {CAT}.{SCH} TO `{sp['app_id']}`")[:2])
json.dump({"sp_id": sp["id"], "app_id": sp["app_id"]}, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".inherit.json"), "w"))
