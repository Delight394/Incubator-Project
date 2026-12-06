-- Warehouse DDL: schemas, staging tables, and ETL metadata tables.
-- Safe to re-run: every statement uses IF NOT EXISTS.
-- The analytics schema is populated by dbt, not by this file.

create schema if not exists staging;
create schema if not exists analytics;
create schema if not exists etl;

-- ---------------------------------------------------------------
-- STAGING: raw copies of the source tables (no cleaning here).
-- No foreign keys on purpose: raw data may be loaded in any order
-- and may contain orphans. Primary keys enable idempotent upserts.
-- _loaded_at records when the warehouse last wrote the row.
-- ---------------------------------------------------------------

create table if not exists staging.categories (
    category_id    int primary key,
    category_name  text,
    description    text,
    created_at     timestamptz,
    updated_at     timestamptz,
    _loaded_at     timestamptz default now()
);

create table if not exists staging.customers (
    customer_id    bigint primary key,
    first_name     text,
    last_name      text,
    email          text,
    phone          text,
    signup_date    date,
    is_active      boolean,
    created_at     timestamptz,
    updated_at     timestamptz,
    _loaded_at     timestamptz default now()
);

create table if not exists staging.addresses (
    address_id     bigint primary key,
    customer_id    bigint,
    address_type   text,
    address_line   text,
    city           text,
    state          text,
    country        text,
    postal_code    text,
    is_default     boolean,
    created_at     timestamptz,
    updated_at     timestamptz,
    _loaded_at     timestamptz default now()
);

create table if not exists staging.products (
    product_id     bigint primary key,
    category_id    int,
    sku            text,
    product_name   text,
    unit_price     numeric,
    cost_price     numeric,
    is_active      boolean,
    created_at     timestamptz,
    updated_at     timestamptz,
    _loaded_at     timestamptz default now()
);

create table if not exists staging.orders (
    order_id            bigint primary key,
    customer_id         bigint,
    shipping_address_id bigint,
    order_date          timestamptz,
    status              text,
    total_amount        numeric,
    created_at          timestamptz,
    updated_at          timestamptz,
    _loaded_at          timestamptz default now()
);

create table if not exists staging.order_items (
    order_item_id  bigint primary key,
    order_id       bigint,
    product_id     bigint,
    quantity       int,
    unit_price     numeric,
    discount_pct   numeric,
    created_at     timestamptz,
    updated_at     timestamptz,
    _loaded_at     timestamptz default now()
);

create table if not exists staging.payments (
    payment_id       bigint primary key,
    order_id         bigint,
    payment_method   text,
    payment_status   text,
    amount           numeric,
    transaction_ref  text,
    paid_at          timestamptz,
    created_at       timestamptz,
    updated_at       timestamptz,
    _loaded_at       timestamptz default now()
);

-- Helpful indexes for incremental queries and joins
create index if not exists ix_orders_updated_at      on staging.orders (updated_at);
create index if not exists ix_order_items_updated_at on staging.order_items (updated_at);
create index if not exists ix_payments_updated_at    on staging.payments (updated_at);

-- ---------------------------------------------------------------
-- ETL METADATA
-- ---------------------------------------------------------------

-- One row per table: where the last successful incremental load stopped.
create table if not exists etl.watermark (
    table_name                 text primary key,
    last_successful_updated_at timestamptz,
    last_run_at                timestamptz
);

-- One row per table per pipeline run.
create table if not exists etl.pipeline_run_log (
    run_id         bigserial primary key,
    table_name     text,
    load_type      text,          -- 'full' or 'incremental'
    started_at     timestamptz,
    finished_at    timestamptz,
    status         text,          -- 'success' or 'failed'
    rows_read      int,
    rows_loaded    int,
    error_message  text
);