"""Shared helper for the system tables tests. Reads DATABRICKS_HOST, DATABRICKS_TOKEN and WAREHOUSE_ID from the environment.
The token is used only to run statements on the SQL warehouse and is never printed or written to a file."""
import json
import os
import re
import time
import urllib.error
import urllib.request

HOST = os.environ["DATABRICKS_HOST"].rstrip("/")
TOKEN = os.environ["DATABRICKS_TOKEN"]
WAREHOUSE = os.environ["WAREHOUSE_ID"]
CATALOG = os.environ.get("CATALOG", "main")


def _call(path, body=None):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + TOKEN, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return json.loads(e.read() or b"{}")


def sql(statement, wait="50s"):
    """Run a statement. Returns (state, column names, rows, error message)."""
    r = _call("/api/2.0/sql/statements", {"statement": statement, "warehouse_id": WAREHOUSE, "wait_timeout": wait})
    while r.get("status", {}).get("state") in ("PENDING", "RUNNING"):
        time.sleep(2)
        r = _call(f"/api/2.0/sql/statements/{r['statement_id']}")
    cols = [c["name"] for c in r.get("manifest", {}).get("schema", {}).get("columns", [])]
    return (r.get("status", {}).get("state"), cols, r.get("result", {}).get("data_array") or [],
            r.get("status", {}).get("error", {}).get("message"))


def mask(text):
    text = re.sub(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", "<id>", str(text))
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", text)
    return re.sub(r"https?://[^\s'\"]+", "<url>", text)
