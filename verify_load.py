from sqlalchemy import text
from src.config import PRIMARY_KEYS
from src.db import source_engine, warehouse_engine

source = source_engine()
wh = warehouse_engine()

print(f"{'table':<14}{'source':>8}{'staging':>9}  match")
print("-" * 40)

with source.connect() as s, wh.connect() as w:
    for table in PRIMARY_KEYS:
        s_count = s.execute(text(f"select count(*) from shop.{table}")).scalar()
        w_count = w.execute(text(f"select count(*) from staging.{table}")).scalar()
        print(f"{table:<14}{s_count:>8}{w_count:>9}  {'OK' if s_count == w_count else 'MISMATCH'}")

    print("\nRun log (latest 14 rows):")
    rows = w.execute(text("""
        select run_id, table_name, load_type, status, rows_read, rows_loaded
        from etl.pipeline_run_log
        order by run_id desc limit 14
    """)).fetchall()
    for r in rows:
        print(r)

source.dispose()
wh.dispose()