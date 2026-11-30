"""Shared helpers for the Zerobus tests. Reads DATABRICKS_HOST and DATABRICKS_TOKEN (your own token, used only to set things up)
from the environment. The service principal secret is created in memory, exported as ZEROBUS_CLIENT_SECRET for this process only,
and deleted with the service principal when the context exits. It is never printed or written to a file."""
import contextlib
import json
import os
import time
import urllib.error
import urllib.request

HOST = os.environ["DATABRICKS_HOST"].rstrip("/")
ADMIN = os.environ["DATABRICKS_TOKEN"]
WAREHOUSE = os.environ.get("WAREHOUSE_ID", "")
CATALOG = os.environ.get("CATALOG", "main")
SCHEMA = os.environ.get("ZEROBUS_SCHEMA", "zerobus_demo")
WORKSPACE_ID = os.environ["ZEROBUS_WORKSPACE_ID"]
REGION = os.environ["ZEROBUS_REGION"]
ENDPOINT = os.environ.get("ZEROBUS_ENDPOINT", f"https://{WORKSPACE_ID}.zerobus.{REGION}.cloud.databricks.com")


def call(path, body=None, method=None, token=None):
    req = urllib.request.Request(HOST + path, data=json.dumps(body).encode() if body is not None else None,
                                 method=method or ("POST" if body is not None else "GET"),
                                 headers={"Authorization": "Bearer " + (token or ADMIN), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw or b"{}")
        except ValueError:
            return e.code, {"raw": raw.decode(errors="replace")[:300]}


def sql(statement, wait="50s"):
    """Run a statement on the warehouse with your own token. Returns (state, rows, error message)."""
    st, r = call("/api/2.0/sql/statements", {"statement": statement, "warehouse_id": WAREHOUSE, "wait_timeout": wait})
    while r.get("status", {}).get("state") in ("PENDING", "RUNNING"):
        time.sleep(1)
        st, r = call(f"/api/2.0/sql/statements/{r['statement_id']}")
    state = r.get("status", {}).get("state")
    return state, r.get("result", {}).get("data_array"), r.get("status", {}).get("error", {}).get("message")


def mask(text):
    return str(text).replace(HOST, "<workspace-url>").replace(WORKSPACE_ID, "<workspace-id>").replace(WAREHOUSE, "<warehouse-id>") if WAREHOUSE else str(text)


@contextlib.contextmanager
def service_principal(table, name="zerobus-demo-sp", scopes=("zerobus",), lifetime="3600s", keep=False):
    """Create a service principal, give it the grants the docs list for `table`, create a scoped OAuth secret and
    export ZEROBUS_CLIENT_ID and ZEROBUS_CLIENT_SECRET. Deletes the secret and the service principal on exit."""
    st, sp = call("/api/2.0/preview/scim/v2/ServicePrincipals", {
        "displayName": name, "active": True, "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServicePrincipal"],
        "entitlements": [{"value": "workspace-access"}]})
    if st not in (200, 201):
        raise SystemExit(f"could not create the service principal: HTTP {st} {sp}")
    sp_id, app_id = sp["id"], sp["applicationId"]
    secret_id = None
    try:
        for g in (f"GRANT USE CATALOG ON CATALOG {CATALOG} TO `{app_id}`",
                  f"GRANT USE SCHEMA ON SCHEMA {CATALOG}.{SCHEMA} TO `{app_id}`",
                  f"GRANT MODIFY, SELECT ON TABLE {table} TO `{app_id}`"):
            state, _, err = sql(g)
            if state != "SUCCEEDED":
                raise SystemExit(f"grant failed: {g}: {err}")
        body = {"lifetime": lifetime}
        if scopes:
            body["scopes"] = list(scopes)
        st, sec = call(f"/api/2.0/accounts/servicePrincipals/{sp_id}/credentials/secrets", body)
        if st != 200:
            raise SystemExit(f"could not create the secret: HTTP {st} {sec}")
        secret_id = sec.get("id")
        os.environ["ZEROBUS_CLIENT_ID"] = app_id
        os.environ["ZEROBUS_CLIENT_SECRET"] = sec["secret"]
        yield {"sp_id": sp_id, "app_id": app_id, "scopes": list(scopes), "secret_scopes": sec.get("scopes")}
    finally:
        os.environ.pop("ZEROBUS_CLIENT_SECRET", None)
        if secret_id:
            call(f"/api/2.0/accounts/servicePrincipals/{sp_id}/credentials/secrets/{secret_id}", method="DELETE")
        if not keep:
            call(f"/api/2.0/preview/scim/v2/ServicePrincipals/{sp_id}", method="DELETE")


# --- A token from a scoped secret -------------------------------------------------------------------------------------
# The SDK's own token request asks for the all-apis scope, which a scoped secret does not have. This provider asks for the
# secret's own scope instead and sends the same headers the SDK sends (authorization and x-databricks-zerobus-table-name).
import base64
import urllib.parse

from zerobus import HeadersProvider


def mint_token(table, scope="zerobus"):
    """Request a Zerobus write token for one table. Returns (HTTP status, token or error body)."""
    cat, sch, _ = table.split(".")
    details = [
        {"type": "unity_catalog_privileges", "privileges": ["USE CATALOG"], "object_type": "CATALOG", "object_full_path": cat},
        {"type": "unity_catalog_privileges", "privileges": ["USE SCHEMA"], "object_type": "SCHEMA", "object_full_path": f"{cat}.{sch}"},
        {"type": "unity_catalog_privileges", "privileges": ["SELECT", "MODIFY"], "object_type": "TABLE", "object_full_path": table},
    ]
    form = urllib.parse.urlencode({
        "grant_type": "client_credentials", "scope": scope,
        "resource": f"api://databricks/workspaces/{WORKSPACE_ID}/zerobusDirectWriteApi",
        "authorization_details": json.dumps(details)}).encode()
    basic = base64.b64encode(f"{os.environ['ZEROBUS_CLIENT_ID']}:{os.environ['ZEROBUS_CLIENT_SECRET']}".encode()).decode()
    req = urllib.request.Request(HOST + "/oidc/v1/token", data=form, headers={"Authorization": "Basic " + basic})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, json.loads(r.read())["access_token"]
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read())
        except ValueError:
            return e.code, {}


class ScopedHeaders(HeadersProvider):
    def __init__(self, table, scope="zerobus"):
        self.table, self.scope, self.token = table, scope, None

    def get_headers(self):
        if self.token is None:
            st, t = mint_token(self.table, self.scope)
            if st != 200:
                raise RuntimeError(f"token request failed: HTTP {st} {t}")
            self.token = t
        return [("authorization", f"Bearer {self.token}"), ("x-databricks-zerobus-table-name", self.table)]

    def invalidate(self):
        self.token = None


# --- A service principal that lives for the whole test run, with one short-lived secret per script ----------------------
SP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".sp.json")
TABLE = f"{CATALOG}.{SCHEMA}.order_events"


def ensure_service_principal(table=TABLE, name="zerobus-demo-sp"):
    """Create the service principal and its grants once. Only ids are saved, never a secret."""
    if os.path.exists(SP_FILE):
        return json.load(open(SP_FILE))
    st, sp = call("/api/2.0/preview/scim/v2/ServicePrincipals", {
        "displayName": name, "active": True, "schemas": ["urn:ietf:params:scim:schemas:core:2.0:ServicePrincipal"],
        "entitlements": [{"value": "workspace-access"}]})
    if st not in (200, 201):
        raise SystemExit(f"could not create the service principal: HTTP {st} {sp}")
    info = {"sp_id": sp["id"], "app_id": sp["applicationId"], "name": name}
    for g in (f"GRANT USE CATALOG ON CATALOG {CATALOG} TO `{info['app_id']}`",
              f"GRANT USE SCHEMA ON SCHEMA {CATALOG}.{SCHEMA} TO `{info['app_id']}`",
              f"GRANT MODIFY, SELECT ON TABLE {table} TO `{info['app_id']}`"):
        state, _, err = sql(g)
        if state != "SUCCEEDED":
            raise SystemExit(f"grant failed: {g}: {err}")
    fd = os.open(SP_FILE, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(info, f)
    return info


@contextlib.contextmanager
def scoped_secret(scopes=("zerobus",), lifetime="3600s"):
    """One short-lived scoped secret for the service principal, kept only in this process, deleted on exit."""
    info = ensure_service_principal()
    st, sec = call(f"/api/2.0/accounts/servicePrincipals/{info['sp_id']}/credentials/secrets", {"lifetime": lifetime, "scopes": list(scopes)})
    if st != 200:
        raise SystemExit(f"could not create the secret: HTTP {st} {sec}")
    os.environ["ZEROBUS_CLIENT_ID"] = info["app_id"]
    os.environ["ZEROBUS_CLIENT_SECRET"] = sec["secret"]
    try:
        yield info
    finally:
        os.environ.pop("ZEROBUS_CLIENT_SECRET", None)
        call(f"/api/2.0/accounts/servicePrincipals/{info['sp_id']}/credentials/secrets/{sec['id']}", method="DELETE")


def new_stream(table=TABLE, properties=None, options=None):
    from zerobus.sdk.shared import TableProperties
    from zerobus.sdk.sync import ZerobusSdk
    sdk = ZerobusSdk(ENDPOINT, HOST)
    return sdk.create_stream(table_properties=properties or TableProperties(table), options=options, headers_provider=ScopedHeaders(table))


def wait_for_rows(where, expected, timeout=90):
    """Poll the table with your own token until `expected` rows match. Returns (seconds, rows seen)."""
    t0 = time.time()
    seen = 0
    while time.time() - t0 < timeout:
        state, rows, _ = sql(f"SELECT COUNT(*) FROM {TABLE} WHERE {where}")
        seen = int(rows[0][0]) if rows else 0
        if seen >= expected:
            return time.time() - t0, seen
        time.sleep(0.5)
    return time.time() - t0, seen
