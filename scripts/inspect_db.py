"""Petit outil de démonstration : affiche ce que contient la base DuckDB.

Utilisation (depuis le dossier sales_pipeline/, après `dbt build`) :
    python scripts/inspect_db.py
"""
import sys
import duckdb

DB = "sales_pipeline.duckdb"

try:
    con = duckdb.connect(DB, read_only=True)
except duckdb.Error as e:
    sys.exit(f"Impossible d'ouvrir {DB} : {e}\n-> Lance d'abord `dbt build` depuis le dossier sales_pipeline/.")

print(f"Base DuckDB : {DB}\n")
print("Tables et vues :")
for name, kind in con.execute(
    "select table_name, table_type from information_schema.tables "
    "where table_schema = 'main' order by table_name"
).fetchall():
    n = con.execute(f'select count(*) from "{name}"').fetchone()[0]
    print(f"  - {name:<15} {kind:<10} {n:>3} lignes")

print("\nTypes des colonnes de stg_customers :")
for col, typ, *_ in con.execute("describe stg_customers").fetchall():
    print(f"  - {col:<14} {typ}")

print("\nAperçu de stg_customers (5 lignes) :")
for row in con.execute("select * from stg_customers limit 5").fetchall():
    print("  ", row)
