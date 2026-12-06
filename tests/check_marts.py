from sqlalchemy import text
from src.db import get_warehouse_engine

engine = get_warehouse_engine()


def show(title, sql):
    print(f"\n--- {title}")
    with engine.connect() as conn:
        for row in conn.execute(text(sql)):
            print("  ", tuple(row))


show("row counts (expect 300 / 48 / 1095 / 3646 / 1583)", """
    select 'dim_customer', count(*) from analytics.dim_customer
    union all select 'dim_product', count(*) from analytics.dim_product
    union all select 'dim_date', count(*) from analytics.dim_date
    union all select 'fact_order_items', count(*) from analytics.fact_order_items
    union all select 'fact_payments', count(*) from analytics.fact_payments
""")

show("facts pointing at a missing dimension row (expect all 0)", """
    select 'items -> customer', count(*) from analytics.fact_order_items f
        left join analytics.dim_customer d on d.customer_key = f.customer_key
        where d.customer_key is null
    union all select 'items -> product', count(*) from analytics.fact_order_items f
        left join analytics.dim_product d on d.product_key = f.product_key
        where d.product_key is null
    union all select 'items -> date', count(*) from analytics.fact_order_items f
        left join analytics.dim_date d on d.date_key = f.order_date_key
        where d.date_key is null
    union all select 'payments -> customer', count(*) from analytics.fact_payments f
        left join analytics.dim_customer d on d.customer_key = f.customer_key
        where d.customer_key is null
    union all select 'payments -> date', count(*) from analytics.fact_payments f
        left join analytics.dim_date d on d.date_key = f.payment_date_key
        where d.date_key is null
""")

show("duplicate customers merged (first row expect 0; then 35's merged orders = the other two added)", """
    select 'customers with id 301-310 in dim', count(*)
        from analytics.dim_customer where customer_id between 301 and 310
    union all select 'fact orders for customer 35 (merged)', count(distinct f.order_id)
        from analytics.fact_order_items f
        join analytics.dim_customer d on d.customer_key = f.customer_key
        where d.customer_id = 35
    union all select 'stg orders for 35', count(*) from analytics_stg.stg_orders where customer_id = 35
    union all select 'stg orders for 302', count(*) from analytics_stg.stg_orders where customer_id = 302
""")

show("revenue: fact vs staging (expect the same number twice)", """
    select 'fact_order_items', sum(line_revenue) from analytics.fact_order_items
    union all select 'staging valid lines', sum(line_revenue)
        from analytics_stg.stg_order_items where is_valid_quantity
""")

show("customers per region (expect no 'Unknown')",
     "select region, count(*) from analytics.dim_customer group by 1 order by 2 desc")

show("orders with no row in the fact (expect 16 = 15 empty orders + order 300)", """
    select count(*) from analytics_stg.stg_orders o
    where not exists (select 1 from analytics.fact_order_items f where f.order_id = o.order_id)
""")

show("which of customer 35/302's orders are missing, and why", """
    select o.order_id, o.customer_id, o.status,
           (select count(*) from analytics_stg.stg_order_items i where i.order_id = o.order_id) as total_lines,
           (select count(*) from analytics_stg.stg_order_items i
              where i.order_id = o.order_id and i.is_valid_quantity) as valid_lines
    from analytics_stg.stg_orders o
    where o.customer_id in (35, 302)
      and not exists (select 1 from analytics.fact_order_items f where f.order_id = o.order_id)
""")

engine.dispose()