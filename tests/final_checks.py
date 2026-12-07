from sqlalchemy import text

from src.db import get_warehouse_engine

engine = get_warehouse_engine()


def show(title, sql):
    print(f"\n--- {title}")
    with engine.connect() as conn:
        for row in conn.execute(text(sql)):
            print("  ", tuple(row))


show("orders per day from 15 Nov (does data thin out at the end of November?)", """
    select cast(order_date as date) as day, count(*) as orders
    from analytics_stg.stg_orders
    where order_date >= '2026-11-15'
    group by 1
    order by 1
""")

show("average orders per day by month (is November lower than October?)", """
    select to_char(order_date, 'YYYY-MM') as month,
           count(*) as orders,
           count(distinct cast(order_date as date)) as active_days,
           round(count(*) * 1.0 / count(distinct cast(order_date as date)), 1) as orders_per_day
    from analytics_stg.stg_orders
    where order_date >= '2026-09-01'
    group by 1
    order by 1
""")

show("orders with no row in the fact (expect 16 = 15 empty orders + order 300)", """
    select count(*) from analytics_stg.stg_orders o
    where not exists (select 1 from analytics.fact_order_items f where f.order_id = o.order_id)
""")

show("customer 35/302 orders missing from the fact, and why (expect valid_lines = 0)", """
    select o.order_id, o.customer_id, o.status,
           (select count(*) from analytics_stg.stg_order_items i where i.order_id = o.order_id) as total_lines,
           (select count(*) from analytics_stg.stg_order_items i
              where i.order_id = o.order_id and i.is_valid_quantity) as valid_lines
    from analytics_stg.stg_orders o
    where o.customer_id in (35, 302)
      and not exists (select 1 from analytics.fact_order_items f where f.order_id = o.order_id)
""")

show("customers with no counted purchase (expect 2)", """
    select count(*) from analytics.dim_customer c
    where not exists (
        select 1 from analytics.fact_order_items f
        where f.customer_key = c.customer_key
          and f.order_status not in ('cancelled', 'refunded')
    )
""")

engine.dispose()