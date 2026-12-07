# Warehouse ERD (star schema)

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_ORDER_ITEMS : "buys"
    DIM_PRODUCT  ||--o{ FACT_ORDER_ITEMS : "sold in"
    DIM_DATE     ||--o{ FACT_ORDER_ITEMS : "ordered on"
    DIM_CUSTOMER ||--o{ FACT_PAYMENTS : "pays"
    DIM_DATE     ||--o{ FACT_PAYMENTS : "attempted on"

    DIM_CUSTOMER {
        text customer_key PK
        bigint customer_id
        text first_name
        text last_name
        text email
        text phone
        date signup_date
        boolean is_active
        text city
        text state
        text country
        text region
    }

    DIM_PRODUCT {
        text product_key PK
        bigint product_id
        text sku
        text product_name
        int category_id
        text category_name
        numeric unit_price
        numeric cost_price
        boolean is_active
    }

    DIM_DATE {
        int date_key PK
        date full_date
        int year
        int quarter
        int month
        text month_name
        int day
        text day_of_week
        boolean is_weekend
    }

    FACT_ORDER_ITEMS {
        bigint order_item_id PK
        bigint order_id
        text customer_key FK
        text product_key FK
        int order_date_key FK
        text order_status
        int quantity
        numeric unit_price
        numeric discount_pct
        numeric line_revenue
        source_updated_at timestamptz
    }

    FACT_PAYMENTS {
        bigint payment_id PK
        bigint order_id
        text customer_key FK
        int payment_date_key FK
        text payment_method
        text payment_status
        numeric amount
        text transaction_ref
        timestamptz paid_at
    }
```

## Layers

| Layer | Schema | Built by | Contents |
|---|---|---|---|
| Staging (raw) | `staging` | Python load | Exact copies of the 7 source tables |
| Cleaned | `analytics_stg` | dbt | `stg_*` views: standardised text, flags, calculated line revenue |
| Intermediate | `analytics_int` | dbt | `int_customer_map`: merges duplicate customers |
| Reference | `analytics_ref` | dbt seed | `state_regions`: state to region |
| Analytics | `analytics` | dbt | The star schema: 3 dimensions and 2 facts |
| Metadata | `etl` | Python load | Watermarks and run log |

## Grain

- **`fact_order_items`**: one row per valid order line item (one product on one order).
  Lines with negative quantity and orders with no line items are excluded.
- **`fact_payments`**: one row per payment attempt. An order can have several attempts,
  so this table has more rows than there are orders.

## Design decisions

1. **Revenue comes from line items, never from `orders.total_amount`.**
   The order header is unreliable: 7 orders are exactly 1,500 above their line items,
   and 3 headers absorbed a negative-quantity line. `line_revenue` is calculated as
   `quantity * unit_price * (1 - discount_pct / 100)`.
2. **Payments are a separate fact table.** Mixing payments (attempts) with order lines
   would multiply rows and inflate revenue. Payment success rate is also an
   attempt-level metric.
3. **`payment_date_key` uses the attempt's `created_at`, not `paid_at`.**
   `paid_at` is null for all 302 failed and pending payments, so it cannot date every row.
4. **Surrogate keys on dimensions.** Ten customers were registered twice. Duplicate source
   IDs (301-310) map to the surviving customer's `customer_key`, so lifetime value is not split.
5. **Payment success rate excludes `pending`.** Pending payments have no final outcome yet.
6. **Surrogate keys are `md5` hashes of the source ID, not row numbers.**
   Row numbers can change when new rows arrive, which would break an incremental fact.
   Hashes are identical on every run.
7. **The incremental filter ignores future-dated rows** when finding the latest timestamp,
   so a single bad future date cannot make dbt skip real changes.