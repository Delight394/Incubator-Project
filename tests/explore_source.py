import pandas as pd
from sqlalchemy import text
from src.db import source_engine


engine = source_engine()

def q(sql):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)

tables = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}


for table, pk in tables.items():
    df = q(f"select * from shop.{table}")
    print("=" * 60)
    print(table.upper(), "| rows:", len(df))
    print("\nNulls per column:")
    print(df.isna().sum()[df.isna().sum() > 0])
    print("\nDuplicate primary keys:", df[pk].duplicated().sum())
    print("updated_at range:", df["updated_at"].min(), "->", df["updated_at"].max())

    # 1. What values exist in text columns that should be categories?
print(q("select status, count(*) from shop.orders group by status order by 2 desc"))
print(q("select payment_method, count(*) from shop.payments group by payment_method order by 2 desc"))
print(q("select payment_status, count(*) from shop.payments group by payment_status order by 2 desc"))

# 2. Duplicate customers hiding behind different capitalisation or spaces?
print(q("""
    select lower(trim(email)) as email_clean, count(*)
    from shop.customers
    group by 1 having count(*) > 1
"""))

# 3. Invalid numbers
print(q("""
    select
        min(quantity) as min_qty, max(quantity) as max_qty,
        min(unit_price) as min_price, max(unit_price) as max_price,
        min(discount_pct) as min_disc, max(discount_pct) as max_disc
    from shop.order_items
"""))

# 4. Orphans: items pointing to orders that don't exist
print(q("""
    select count(*) as orphan_items
    from shop.order_items oi
    left join shop.orders o on o.order_id = oi.order_id
    where o.order_id is null
"""))
# Are the duplicate emails really the same person, or just a shared email?
print(q("""
    select customer_id, first_name, last_name, email, signup_date
    from shop.customers
    where lower(trim(email)) in (
        select lower(trim(email)) from shop.customers
        where email is not null
        group by 1 having count(*) > 1
    )
    order by lower(trim(email))
"""))

# How many rows are dated in the future?
print(q("select count(*) from shop.order_items where updated_at > now()"))# Do orders point to the duplicate customer IDs?
print(q("""
    select customer_id, count(*) as orders
    from shop.orders
    where customer_id between 301 and 310
    group by customer_id order by customer_id
"""))

# bad-quantity rows
print(q("""
    select oi.order_item_id, oi.order_id, oi.quantity, oi.unit_price, o.status, o.total_amount
    from shop.order_items oi
    join shop.orders o on o.order_id = oi.order_id
    where oi.quantity < 0
"""))
print(q("""
    select o.order_id, o.total_amount,
           round(sum(oi.quantity * oi.unit_price * (1 - oi.discount_pct/100.0)), 2) as items_total,
           count(*) as lines
    from shop.orders o
    join shop.order_items oi on oi.order_id = o.order_id
    where o.order_id in (300, 600, 900, 1200, 1500)
    group by o.order_id, o.total_amount
    order by o.order_id
"""))
print(q("""
    with items as (
        select order_id,
               round(sum(quantity * unit_price * (1 - discount_pct/100.0)), 2) as items_total
        from shop.order_items
        group by order_id
    )
    select round(o.total_amount - i.items_total, 2) as diff,
           count(*) as orders
    from shop.orders o
    left join items i on i.order_id = o.order_id
    group by 1
    order by 2 desc
"""))

print(q("""
    with items as (
        select order_id,
               round(sum(quantity * unit_price * (1 - discount_pct/100.0)), 2) as items_total
        from shop.order_items
        group by order_id
    )
    select o.order_id, o.status, o.order_date::date as order_date,
           o.total_amount, i.items_total,
           round(o.total_amount - i.items_total, 2) as diff
    from shop.orders o
    left join items i on i.order_id = o.order_id
    where i.items_total is null or o.total_amount <> i.items_total
    order by diff nulls first
"""))
engine.dispose()