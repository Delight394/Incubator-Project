from sqlalchemy import text
from src.db import get_warehouse_engine

engine = get_warehouse_engine()

with engine.connect() as conn:
    rows = conn.execute(text("""
        select run_id, table_name, load_type, status, rows_loaded,
               left(coalesce(error_message, ''), 60)
        from etl.pipeline_run_log
        order by run_id desc
        limit 12
    """)).fetchall()
    wm = conn.execute(text(
        "select table_name, last_successful_updated_at from etl.watermark order by 1"
    )).fetchall()

print(f"{'id':>3}  {'table':<12}{'type':<12}{'status':<9}{'loaded':>7}  error")
for r in rows:
    print(f"{r[0]:>3}  {r[1]:<12}{r[2]:<12}{r[3]:<9}{r[4]:>7}  {r[5]}")

print("\nWatermarks:")
for r in wm:
    print(f"  {r[0]:<14}{r[1]}")

engine.dispose()