"""Helpers for the REPLACE USING tests: upload a snapshot file to the volume, run SQL, show a table."""
import os
import urllib.request

import common as c

SCHEMA = f"{c.CATALOG}.replace_demo"
VOLUME_PATH = f"/Volumes/{c.CATALOG}/replace_demo/snapshots"
DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")


def upload(name, folder=""):
    path = f"{VOLUME_PATH}/{folder}{name}".replace("//", "/")
    with open(os.path.join(DATA, name), "rb") as f:
        body = f.read()
    req = urllib.request.Request(c.HOST + "/api/2.0/fs/files" + path + "?overwrite=true", data=body, method="PUT",
                                 headers={"Authorization": "Bearer " + c.TOKEN, "Content-Type": "application/octet-stream"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.status


def run(statement, show=True, wait="50s"):
    st, cols, rows, err = c.sql(statement, wait=wait)
    if show:
        print(f"{st:10} {statement.strip().splitlines()[0][:110]} {c.mask(err or '')[:600]}")
    return st, cols, rows, err


def table(statement, label=""):
    st, cols, rows, err = c.sql(statement)
    print(f"-- {label} ({st}) {c.mask(err or '')[:300]}")
    if st == "SUCCEEDED":
        print(" | ".join(cols))
        for r in rows:
            print(" | ".join("" if v is None else str(v) for v in r))
    return rows
