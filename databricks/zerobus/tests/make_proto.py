#!/usr/bin/env python3
"""Step 3.5, part 1: generate a protobuf schema from the table, then compile it.

Uses the generator that ships with the Zerobus SDK (zerobus.tools.generate_proto), with your own setup token to read the
table schema from Unity Catalog. Writes tests/proto/order_event.proto and tests/proto/order_event_pb2.py."""
import os
import subprocess
import sys

from zerobus.tools import generate_proto as g

import zb_common as z

here = os.path.join(os.path.dirname(os.path.abspath(__file__)), "proto")
info = g.fetch_table_info(z.HOST, z.ADMIN, z.TABLE)
columns = g.extract_columns(info)
print("columns:", [(c["name"], c["type_text"], "nullable" if c["nullable"] else "required") for c in columns])
g.generate_proto_file("OrderEvent", columns, os.path.join(here, "order_event.proto"))
subprocess.run([sys.executable, "-m", "grpc_tools.protoc", f"-I{here}", f"--python_out={here}", os.path.join(here, "order_event.proto")], check=True)
print(open(os.path.join(here, "order_event.proto")).read())
