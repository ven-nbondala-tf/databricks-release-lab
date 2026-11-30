"""Delete the demo service principal (which also removes its secrets) and the local tests/.sp.json file.
The table, the view and the materialized view are kept. Drop them yourself when you no longer need them."""
import json
import os

import zb_common as z

path = os.path.join(os.path.dirname(__file__), ".sp.json")
if not os.path.exists(path):
    raise SystemExit("no tests/.sp.json, nothing to delete")
sp = json.load(open(path))
st, secrets = z.call(f"/api/2.0/accounts/servicePrincipals/{sp['sp_id']}/credentials/secrets")
for s in (secrets or {}).get("secrets", []):
    z.call(f"/api/2.0/accounts/servicePrincipals/{sp['sp_id']}/credentials/secrets/{s['id']}", method="DELETE")
    print("deleted secret", z.mask(s["id"]))
st, _ = z.call(f"/api/2.0/preview/scim/v2/ServicePrincipals/{sp['sp_id']}", method="DELETE")
print("delete service principal: HTTP", st)
os.remove(path)
print("removed tests/.sp.json")
