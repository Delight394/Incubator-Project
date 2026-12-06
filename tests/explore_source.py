import pandas as pd
from sqlalchemy import text
from src.db import source_engine

TABLES = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id",
}

# Order totals calculated from line items, reused by several checks.
ITEMS_CTE = """
    with items as (
        select order_id,
               round(sum(quantity * unit_price * (1 - discount_pct/100.0)), 2) as items_total
        from shop.order_items
        group by order_id
    )
"""


def q(engine, sql):
    """Run a query and return a DataFrame."""
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn)


def show(engine, sql):
    """Run a query and print the result with a blank line after it."""
    print(q(engine, sql))
    print()


# --- 1. Table-level profile -------------------------------------------------

def profile_tables(engine):
    """Row count, nulls, duplicate primary keys and updated_at range per table."""
    for table, pk in TABLES.items():
        df = q(engine, f"select * from shop.{table}")
        nulls = df.isna().sum()
        print("=" * 60)
        print(table.upper(), "| rows:", len(df))
        print("\nNulls per column:")
        print(nulls[nulls > 0])
        print("\nDuplicate primary keys:", df[pk].duplicated().sum())
        print("updated_at range:", df["updated_at"].min(), "->", df["updated_at"].max())
    print()


# --- 2. Categorical values --------------------------------------------------

def check_categories(engine):
    """What values exist in text columns that should be categories?"""
    show(engine, "select status, count(*) from shop.orders group by status order by 2 desc")
    show(engine, "select payment_method, count(*) from shop.payments group by payment_method order by 2 desc")
    show(engine, "select payment_status, count(*) from shop.payments group by payment_status order by 2 desc")


# --- 3. Duplicate customers -------------------------------------------------

def check_duplicate_customers(engine):
    """Duplicate emails hiding behind different capitalisation or spaces."""
    show(engine, """
        select lower(trim(email)) as email_clean, count(*)
        from shop.customers
        group by 1 having count(*) > 1
    """)

    # Are the duplicate emails really the same person, or just a shared email?
    show(engine, """
        select customer_id, first_name, last_name, email, signup_date
        from shop.customers
        where lower(trim(email)) in (
            select lower(trim(email)) from shop.customers
            where email is not null
            group by 1 having count(*) > 1
        )
        order by lower(trim(email))
    """)

    # Do orders point to the duplicate customer IDs?
    show(engine, """
        select customer_id, count(*) as orders
        from shop.orders
        where customer_id between 301 and 310
        group by customer_id order by customer_id
    """)


# --- 4. Invalid values in order_items --------------------------------------

def check_invalid_numbers(engine):
    """Min/max of the numeric columns in order_items."""
    show(engine, """
        select
            min(quantity) as min_qty, max(quantity) as max_qty,
            min(unit_price) as min_price, max(unit_price) as max_price,
            min(discount_pct) as min_disc, max(discount_pct) as max_disc
        from shop.order_items
    """)


def check_bad_quantities(engine):
    """Rows with negative quantity, and what they did to the order header."""
    show(engine, """
        select oi.order_item_id, oi.order_id, oi.quantity, oi.unit_price,
               o.status, o.total_amount
        from shop.order_items oi
        join shop.orders o on o.order_id = oi.order_id
        where oi.quantity < 0
    """)

    show(engine, """
        select o.order_id, o.total_amount,
               round(sum(oi.quantity * oi.unit_price * (1 - oi.discount_pct/100.0)), 2) as items_total,
               count(*) as lines
        from shop.orders o
        join shop.order_items oi on oi.order_id = o.order_id
        where o.order_id in (300, 600, 900, 1200, 1500)
        group by o.order_id, o.total_amount
        order by o.order_id
    """)


# --- 5. Referential integrity and timestamps -------------------------------

def check_orphans(engine):
    """Items pointing to orders that don't exist."""
    show(engine, """
        select count(*) as orphan_items
        from shop.order_items oi
        left join shop.orders o on o.order_id = oi.order_id
        where o.order_id is null
    """)


def check_future_dates(engine):
    """Rows dated in the future (a risk for watermark-based loads)."""
    show(engine, "select count(*) as future_items from shop.order_items where updated_at > now()")


# --- 6. Order header vs line items -----------------------------------------

def check_header_vs_lines(engine):
    """Distribution of the difference between order total and line-item total."""
    show(engine, ITEMS_CTE + """
        select round(o.total_amount - i.items_total, 2) as diff,
               count(*) as orders
        from shop.orders o
        left join items i on i.order_id = o.order_id
        group by 1
        order by 2 desc
    """)


def list_mismatched_orders(engine):
    """Every order whose header total differs from its lines, or that has no lines."""
    show(engine, ITEMS_CTE + """
        select o.order_id, o.status, o.order_date::date as order_date,
               o.total_amount, i.items_total,
               round(o.total_amount - i.items_total, 2) as diff
        from shop.orders o
        left join items i on i.order_id = o.order_id
        where i.items_total is null or o.total_amount <> i.items_total
        order by diff nulls first
    """)


def main():
    engine = source_engine()
    try:
        profile_tables(engine)
        check_categories(engine)
        check_duplicate_customers(engine)
        check_invalid_numbers(engine)
        check_bad_quantities(engine)
        check_orphans(engine)
        check_future_dates(engine)
        check_header_vs_lines(engine)
        list_mismatched_orders(engine)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()