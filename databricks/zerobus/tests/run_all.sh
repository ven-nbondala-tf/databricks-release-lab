#!/usr/bin/env bash
# Run the whole Zerobus example on a fresh table and save each step's output in tests/.
# Needs: DATABRICKS_HOST, DATABRICKS_TOKEN, WAREHOUSE_ID, CATALOG, ZEROBUS_WORKSPACE_ID, ZEROBUS_REGION in the environment.
set -euo pipefail
cd "$(dirname "$0")/.."
PY=.venv/bin/python
clean() { sed -E 's/\x1b\[[0-9;]*m//g' | grep -v -E ' (INFO|WARN|ERROR) |NotOpenSSLWarning|warnings.warn' || true; }
$PY tests/setup_table.py 2>&1 | clean | tee tests/setup_output.txt
$PY tests/send_json.py 1000 json 2>&1 | clean | tee tests/json_output.txt
$PY tests/make_proto.py 2>&1 | clean > tests/proto_schema_output.txt
$PY tests/send_proto.py 1000 proto 2>&1 | clean | tee tests/proto_output.txt
$PY tests/send_rest.py 2>&1 | clean | tee tests/rest_output.txt
$PY tests/schema_rules.py 2>&1 | clean | tee tests/schema_output.txt
$PY tests/dedupe.py 2>&1 | clean | tee tests/dedupe_output.txt
