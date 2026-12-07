from sqlalchemy import text
from src.db import get_warehouse_engine

engine = get_warehouse_engine()

with engine.connect() as conn:
    rows = conn.execute(text("""
        select table_schema, table_name
        from information_schema.tables
        where table_schema in ('staging', 'analytics', 'etl')
        order by table_schema, table_name
    """)).fetchall()

for schema, table in rows:
    print(f"{schema}.{table}")

print(f"\nTotal tables: {len(rows)}")
engine.dispose()