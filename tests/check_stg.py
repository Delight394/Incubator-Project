from sqlalchemy import text
from src.db import get_warehouse_engine

engine = get_warehouse_engine()

views = ["stg_categories", "stg_products", "stg_customers", "stg_addresses",
         "stg_orders", "stg_order_items", "stg_payments"]


def show(title, sql):
    print(f"\n--- {title}")
    with engine.connect() as conn:
        for row in conn.execute(text(sql)):
            print("  ", tuple(row))


print("Row counts (should equal the staging tables):")
with engine.connect() as conn:
    for v in views:
        n = conn.execute(text(f"select count(*) from analytics_stg.{v}")).scalar()
        print(f"  {v:<18}{n}")

show("order status after cleaning (expect 6 values, completed = 959)",
     "select status, count(*) from analytics_stg.stg_orders group by 1 order by 2 desc")
show("invalid quantity lines (expect 5)",
     "select count(*) from analytics_stg.stg_order_items where not is_valid_quantity")
show("duplicate customer sample (names and emails should now match in casing)",
     "select customer_id, first_name, last_name, email from analytics_stg.stg_customers "
     "where customer_id in (35, 302) order by 1")
show("address values for the region seed: country, state, count",
     "select country, state, count(*) from analytics_stg.stg_addresses group by 1, 2 order by 1, 2")
show("address_type values",
     "select address_type, count(*) from analytics_stg.stg_addresses group by 1")

engine.dispose()