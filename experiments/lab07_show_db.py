"""Print the schema and the content of hotel.db (sqlite3, read-only queries)."""

import sqlite3
import sys

db = sys.argv[1] if len(sys.argv) > 1 else "hotel.db"
con = sqlite3.connect(db)
print("-- tables:", [r[0] for r in con.execute(
    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")])
for (sql,) in con.execute("SELECT sql FROM sqlite_master WHERE name IN "
                          "('rooms','guests','reservations') ORDER BY name"):
    print(sql + ";")
print("-- foreign keys of reservations:",
      [(r[3], f"{r[2]}.{r[4]}") for r in con.execute("PRAGMA foreign_key_list(reservations)")])
print("-- trigger:", con.execute("SELECT name FROM sqlite_master WHERE type='trigger'").fetchall())
for table in ("rooms", "guests", "reservations"):
    cur = con.execute(f"SELECT * FROM {table}")  # table names are constants, not user input
    print(f"-- SELECT * FROM {table}:", [d[0] for d in cur.description])
    for row in cur.fetchall():
        print("  ", row)
print("-- alembic_version:", con.execute("SELECT version_num FROM alembic_version").fetchall())
con.close()
