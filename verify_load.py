from sqlalchemy import text
from src.config import PRIMARY_KEYS
from src.db import get_source_engine, get_warehouse_engine

source = get_source_engine()
wh = get_warehouse_engine()

print(f"{'table':<14}{'source':>8}{'staging':>9}  match")
print("-" * 40)

with source.connect() as s, wh.connect() as w:
    for table in PRIMARY_KEYS:
        s_count = s.execute(text(f"select count(*) from shop.{table}")).scalar()
        w_count = w.execute(text(f"select count(*) from staging.{table}")).scalar()
        print(f"{table:<14}{s_count:>8}{w_count:>9}  {'OK' if s_count == w_count else 'MISMATCH'}")

    print("\nWatermarks:")
    for r in w.execute(text(
        "select table_name, last_successful_updated_at from etl.watermark order by table_name"
    )):
        print(f"  {r[0]:<14}{r[1]}")

    print("\nRun log (latest 21 rows = 3 runs):")
    print(f"  {'id':>3}  {'table':<12}{'type':<13}{'status':<9}{'read':>5}{'loaded':>8}")
    for r in w.execute(text("""
        select run_id, table_name, load_type, status, rows_read, rows_loaded
        from etl.pipeline_run_log
        order by run_id desc limit 21
    """)):
        print(f"  {r[0]:>3}  {r[1]:<12}{r[2]:<13}{r[3]:<9}{r[4]:>5}{r[5]:>8}")

source.dispose()
wh.dispose()