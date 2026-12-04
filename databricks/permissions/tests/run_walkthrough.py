#!/usr/bin/env python3
"""Tests 1 to 4: one request through every layer, inheritance, BROWSE and ownership, with a test service principal.

    python tests/run_walkthrough.py

The service principal runs each query as itself on the SQL warehouse. Every grant is revoked and the service principal is deleted at the end."""
import lab
from lab import CAT, SCH, admin, show

T = f"{CAT}.{SCH}.sales"
Q = f"SELECT region, SUM(amount) AS amount FROM {T} GROUP BY region ORDER BY region"
for s in (f"CREATE SCHEMA IF NOT EXISTS {CAT}.{SCH}",
          f"CREATE OR REPLACE TABLE {T} (region STRING, product STRING, amount DECIMAL(10,2))",
          f"INSERT INTO {T} VALUES ('North','Laptop',900),('North','Phone',500),('South','Laptop',950),('South','Phone',450),('East','Tablet',300),('West','Monitor',250)"):
    admin(s)
sp = lab.create_sp("perm-test-sp", ("workspace-access",))
lab.secret_token(sp)
P = f"`{sp['app_id']}`"
try:
    print("== Test 1: one request through every layer (the service principal runs the same query each time)")
    show("1a no SQL entitlement (workspace access only)", lab.sql_as(sp, Q))
    print("   add entitlement databricks-sql-access:", lab.entitlement(sp, "add", "databricks-sql-access")); import time; time.sleep(10)
    show("1a2 entitlement added, still the OLD token", lab.sql_as(sp, Q))
    lab.secret_token(sp)
    show("1b SQL entitlement, NEW token, no CAN USE on the warehouse", lab.sql_as(sp, Q))
    print("   grant CAN_USE on the warehouse:", lab.warehouse_acl(sp)); time.sleep(5)
    show("1c warehouse, no USE CATALOG", lab.sql_as(sp, Q))
    admin(f"GRANT USE CATALOG ON CATALOG {CAT} TO {P}")
    show("1d USE CATALOG, no USE SCHEMA", lab.sql_as(sp, Q))
    admin(f"GRANT USE SCHEMA ON SCHEMA {CAT}.{SCH} TO {P}")
    show("1e USE SCHEMA, no SELECT", lab.sql_as(sp, Q))
    admin(f"GRANT SELECT ON TABLE {T} TO {P}")
    show("1f SELECT granted: everything in place", lab.sql_as(sp, Q))

    print("\n== Test 2: inheritance. SELECT on the schema covers a table created later")
    admin(f"REVOKE SELECT ON TABLE {T} FROM {P}")
    show("2a table grant revoked, no SELECT", lab.sql_as(sp, Q))
    admin(f"GRANT SELECT ON SCHEMA {CAT}.{SCH} TO {P}")
    show("2b SELECT on the schema", lab.sql_as(sp, Q))
    admin(f"CREATE OR REPLACE TABLE {CAT}.{SCH}.created_later AS SELECT * FROM {T}")
    show("2c table created after the grant, no new grant", lab.sql_as(sp, f"SELECT COUNT(*) FROM {CAT}.{SCH}.created_later"))
    admin(f"REVOKE SELECT ON SCHEMA {CAT}.{SCH} FROM {P}")
    admin(f"REVOKE USE SCHEMA ON SCHEMA {CAT}.{SCH} FROM {P}")
    admin(f"REVOKE USE CATALOG ON CATALOG {CAT} FROM {P}")

    print("\n== Test 3: BROWSE. Names are visible, data is not")
    admin(f"GRANT BROWSE ON CATALOG {CAT} TO {P}")
    show("3a names from information_schema.tables", lab.sql_as(sp, f"SELECT table_name FROM {CAT}.information_schema.tables WHERE table_schema = '{SCH}'"))
    st, code, msg, rows = lab.sql_as(sp, f"SELECT table_name FROM {CAT}.information_schema.tables WHERE table_schema = '{SCH}'")
    print("   table names the service principal sees:", sorted(r[0] for r in rows))
    show("3b data with BROWSE only", lab.sql_as(sp, Q))
    admin(f"REVOKE BROWSE ON CATALOG {CAT} FROM {P}")

    print("\n== Test 4: ownership. An owner with no explicit grants")
    admin(f"CREATE OR REPLACE TABLE {CAT}.{SCH}.owned AS SELECT * FROM {T}")
    print("   transfer ownership to the service principal:", admin(f"ALTER TABLE {CAT}.{SCH}.owned OWNER TO {P}")[:2])
    OQ = f"SELECT COUNT(*) FROM {CAT}.{SCH}.owned"
    show("4a owner, no USE CATALOG or USE SCHEMA", lab.sql_as(sp, OQ))
    admin(f"GRANT USE CATALOG ON CATALOG {CAT} TO {P}")
    admin(f"GRANT USE SCHEMA ON SCHEMA {CAT}.{SCH} TO {P}")
    show("4b owner with USE CATALOG and USE SCHEMA only", lab.sql_as(sp, OQ))
    show("4c owner changes the data (INSERT)", lab.sql_as(sp, f"INSERT INTO {CAT}.{SCH}.owned VALUES ('Test','Item',1)"))
    show("4d owner reads a table it does not own", lab.sql_as(sp, Q))
    print("   SHOW GRANTS on the owned table (the owner is not listed with ALL PRIVILEGES):", admin(f"SHOW GRANTS ON TABLE {CAT}.{SCH}.owned")[2])
finally:
    print("\n== Cleanup")
    for g in (f"REVOKE USE SCHEMA ON SCHEMA {CAT}.{SCH} FROM {P}", f"REVOKE USE CATALOG ON CATALOG {CAT} FROM {P}"):
        print("  ", g.split(" FROM ")[0], admin(g)[:2])
    print("   transfer the owned table back:", admin(f"ALTER TABLE {CAT}.{SCH}.owned OWNER TO `{lab.api('GET', '/api/2.0/preview/scim/v2/Me')[1]['userName']}`")[:2])
    print("   service principal deleted: HTTP", lab.delete_sp(sp))
