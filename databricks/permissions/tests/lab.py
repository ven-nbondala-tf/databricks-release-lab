"""Helpers for the permission tests: a test service principal that runs SQL as itself, and the setup calls that grant or revoke things.
Your own token (DATABRICKS_TOKEN) does the setup. The service principal's secret is kept in memory only and deleted with it."""
import base64
import json
import time
import urllib.error
import urllib.parse
import urllib.request

import common as c

CAT = c.CATALOG
SCH = "perm_demo"


def api(method, path, body=None, token=None, form=None, basic=None):
    data = urllib.parse.urlencode(form).encode() if form else (json.dumps(body).encode() if body is not None else None)
    headers = {"Content-Type": "application/x-www-form-urlencoded" if form else "application/json"}
    headers["Authorization"] = ("Basic " + basic) if basic else "Bearer " + (token or c.TOKEN)
    req = urllib.request.Request(c.HOST + path, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"{}")
        except ValueError:
            return e.code, {"raw": raw[:300].decode(errors="replace")}


def create_sp(name, entitlements=("workspace-access",)):
    st, sp = api("POST", "/api/2.0/preview/scim/v2/ServicePrincipals", {
        "displayName": name, "active": True, "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServicePrincipal"],
        "entitlements": [{"value": e} for e in entitlements]})
    if st not in (200, 201):
        raise SystemExit(f"could not create {name}: HTTP {st} {sp}")
    return {"id": sp["id"], "app_id": sp["applicationId"], "name": name, "secret_id": None, "token": None}


def secret_token(sp):
    st, sec = api("POST", f"/api/2.0/accounts/servicePrincipals/{sp['id']}/credentials/secrets", {"lifetime": "7200s"})
    sp["secret_id"] = sec.get("id")
    basic = base64.b64encode(f"{sp['app_id']}:{sec['secret']}".encode()).decode()
    st, tok = api("POST", "/oidc/v1/token", basic=basic, form={"grant_type": "client_credentials", "scope": "all-apis"})
    sp["token"] = tok["access_token"]
    return sp


def delete_sp(sp):
    if sp.get("secret_id"):
        api("DELETE", f"/api/2.0/accounts/servicePrincipals/{sp['id']}/credentials/secrets/{sp['secret_id']}")
    return api("DELETE", f"/api/2.0/preview/scim/v2/ServicePrincipals/{sp['id']}")[0]


def entitlement(sp, op, name):
    """op is add or remove."""
    body = {"schemas": ["urn:ietf:params:scim:api:messages:2.0:PatchOp"],
            "Operations": [{"op": op, "path": "entitlements", "value": [{"value": name}]}]}
    return api("PATCH", f"/api/2.0/preview/scim/v2/ServicePrincipals/{sp['id']}", body)[0]


def warehouse_acl(sp, level="CAN_USE"):
    return api("PATCH", f"/api/2.0/permissions/warehouses/{c.WAREHOUSE}",
               {"access_control_list": [{"service_principal_name": sp["app_id"], "permission_level": level}]})[0]


def sql_as(sp, statement):
    """Run a statement as the service principal on the warehouse. Returns (state, error_code, message, rows)."""
    st, r = api("POST", "/api/2.0/sql/statements", {"statement": statement, "warehouse_id": c.WAREHOUSE, "wait_timeout": "50s"}, token=sp["token"])
    if st != 200 or "status" not in r:
        return f"HTTP {st}", r.get("error_code"), c.mask(r.get("message", json.dumps(r)))[:500], []
    while r.get("status", {}).get("state") in ("PENDING", "RUNNING"):
        time.sleep(2)
        st, r = api("GET", f"/api/2.0/sql/statements/{r['statement_id']}", token=sp["token"])
    s = r["status"]
    return s.get("state"), s.get("error", {}).get("error_code"), c.mask(s.get("error", {}).get("message", ""))[:600], r.get("result", {}).get("data_array", [])


def admin(statement):
    st, cols, rows, err = c.sql(statement)
    return st, c.mask(err or ""), rows


def show(label, res):
    state, code, msg, rows = res
    print(f"{label:46} {state}" + (f"  rows={len(rows)}" if state == "SUCCEEDED" else f"  [{code}] {msg}"))
