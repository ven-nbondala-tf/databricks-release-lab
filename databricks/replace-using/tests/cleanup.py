#!/usr/bin/env python3
"""Delete the demo pipeline, its workspace notebook and, with --all, the schema with its tables and volume."""
import json
import os
import sys
import urllib.request

import common as c

state = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".pipeline.json")
if os.path.exists(state):
    s = json.load(open(state))
    for url, body in ((f"/api/2.0/pipelines/{s['pipeline_id']}", None), ("/api/2.0/workspace/delete", {"path": s["workspace_path"]})):
        req = urllib.request.Request(c.HOST + url, data=json.dumps(body).encode() if body else None, method="DELETE" if not body else "POST",
                                     headers={"Authorization": "Bearer " + c.TOKEN, "Content-Type": "application/json"})
        try:
            print(url.split("/")[3], urllib.request.urlopen(req).status)
        except Exception as e:
            print("failed", url.split("/")[3], str(e)[:100])
    os.remove(state)
if "--all" in sys.argv:
    print(c.sql(f"DROP SCHEMA IF EXISTS {c.CATALOG}.replace_demo CASCADE")[0])
