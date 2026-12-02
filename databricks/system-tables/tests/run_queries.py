#!/usr/bin/env python3
"""Run the SQL files in a folder, save the masked results as text and as an HTML card for a screenshot.

    python tests/run_queries.py sql/part1 [table for query 03]

The card shows the query and its result. Emails, UUIDs, long ids and URLs are masked."""
import glob
import html
import os
import re
import sys

import common as c

folder = sys.argv[1]
table = sys.argv[2] if len(sys.argv) > 2 else None
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", os.path.basename(folder.rstrip("/")))
os.makedirs(out, exist_ok=True)


def clean(v):
    v = "" if v is None else str(v)
    v = c.mask(v)
    v = re.sub(r"\[dev [^\]]+\]", "[dev <user>]", v)
    if os.environ.get("MASK_NAME"):  # a personal name to hide, set it in your shell
        v = re.sub(os.environ["MASK_NAME"] + r"\w*", "<user>", v, flags=re.I)
    v = re.sub(r"\b[0-9a-f]{12,}\b", "<id>", v)
    return re.sub(r"\b\d{10,}\b", "<id>", v)


for path in sorted(glob.glob(os.path.join(folder, "*.sql"))):
    name = os.path.basename(path)[:-4]
    text = open(path).read().strip()
    run = text.replace("<catalog>.<schema>.<table>", table) if table else text
    st, cols, rows, err = c.sql(run, wait="50s")
    lines = [f"{name}: {st} {c.mask(err or '')}", " | ".join(cols)] + [" | ".join(clean(v) for v in r) for r in rows]
    open(os.path.join(out, name + ".txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines[:14]) + "\n")
    shown = text if st == "SUCCEEDED" else text
    body = "".join("<tr>" + "".join(f"<td>{html.escape(clean(v))}</td>" for v in r) + "</tr>" for r in rows[:10])
    head = "".join(f"<th>{html.escape(x)}</th>" for x in cols)
    card = f"""<!doctype html><html><head><meta charset="utf-8"><style>
body{{margin:0;padding:28px;background:#F7F5F0;font-family:Inter,Helvetica,Arial,sans-serif;color:#1E2329;width:1120px}}
pre{{background:#1E2329;color:#E8E6E1;border-radius:10px;padding:16px 20px;font:14px/1.45 ui-monospace,Menlo,monospace;margin:0 0 16px;white-space:pre-wrap}}
table{{border-collapse:collapse;width:100%;background:#fff;border:1px solid #D9D5CC;font-size:14px}}
th{{background:#ECE9E2;text-align:left;padding:8px 12px}}td{{padding:8px 12px;border-top:1px solid #E5E2DA;font-family:ui-monospace,Menlo,monospace;font-size:13px}}
</style></head><body><pre>{html.escape(text)}</pre><table><tr>{head}</tr>{body}</table></body></html>"""
    open(os.path.join(out, name + ".html"), "w").write(card)
