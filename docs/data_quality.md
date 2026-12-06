
# Data Quality Report

Source: Supabase PostgreSQL, schema `shop` (read-only).
Profiled on: 2026-12-05 using `explore_source.py`.

## Summary

| Metric | Value |
|---|---|
| Tables profiled | 7 |
| Distinct problem types found | 13 |
| Handled in dbt (staging 8, marts 3) | 11 |
| Handled in Python load | 1 |
| Left untouched (not used in analysis) | 1 |
| Expected nulls (not defects) | 2 |

## Problems found

| # | Table | Problem | Evidence | Impact | How we will handle it | Layer |
|---|-------|---------|----------|--------|-----------------|-------|
| 1 | orders | `status` has inconsistent casing | `completed` 822, `Completed` 69, `COMPLETE` 68 (959 total completed) | Counts and revenue filters by status would miss rows | Standardise with `lower(trim(status))`; map `complete` to `completed` | dbt staging |
| 2 | customers | Duplicate customers (same person registered twice) | 10 email pairs; duplicate IDs 301-310, originals 32-42 | Lifetime value and new/returning counts are wrong | Keep earliest signup as the real customer; map duplicate IDs to it in `dim_customer` | dbt staging/marts |
| 3 | customers | Inconsistent name casing | `ADEBAYO` vs `Adebayo` | Duplicates are hard to spot; ugly reports | `initcap(trim(...))` on first and last name | dbt staging |
| 4 | customers | Inconsistent email casing | `FUNKE.OKONKWO34@EXAMPLE.COM` | Same email treated as different | `lower(trim(email))` | dbt staging |
| 5 | customers | Missing email | 15 nulls | Cannot be used to detect duplicates | Keep the row; do not drop customers with orders; flag as `unknown` | dbt staging |
| 6 | customers | Missing phone | 12 nulls | Minor, phone is not used in analysis | Keep as null | none |
| 7 | order_items | Negative quantity | 5 rows (quantity = -1) on orders 300, 600, 900, 1200, 1500 | Reduces revenue; looks like data entry error or an unrecorded return | Exclude from `fact_order_items` in dbt staging and log them in a rejected-rows check | dbt staging |
| 8 | addresses | `postal_code` entirely null | 465 of 465 rows | Column is useless | Drop `postal_code` from the staging model | dbt staging |
| 9 | products | Missing `cost_price` | 5 nulls out of 48 | Profit margin cannot be calculated for these products | Keep the row; margin set to null; document in dbt column description | dbt marts |
| 10 | order_items | Future-dated `updated_at` | 15 rows after 2026-12-05 (max 2026-12-13) | A watermark set from max(updated_at) could skip real changes later | Cap the watermark at the pipeline start time; never use max(updated_at) blindly | Python load |
| 11 | orders | Negative `total_amount` | Order 300 has total = -5500, matching its single bad line | Monthly revenue would be understated | Exclude from revenue calculations; flag with a dbt test (`total_amount >= 0`) | dbt staging |
| 12 | orders | Header total does not match line items | 7 orders, each exactly +1,500 | Revenue from the header would be overstated | Revenue calculated from `order_items`; dbt test compares header vs lines and warns | dbt marts |
| 13 | orders | Orders with no line items | 15 orders | Inflate order counts without contributing revenue | Keep in staging; exclude from `fact_order_items` since there is nothing to record | dbt marts |


## Nulls that are expected (not defects)

| Table | Column | Count | Why this is correct |
|---|---|---|---|
| payments | `transaction_ref` | 85 | Matches the 85 `pending` payments; no transaction exists yet |
| payments | `paid_at` | 302 | Equals 217 `failed` + 85 `pending`; unpaid payments have no paid time |

## Business definitions I chose

| Metric | Definition | Reason |
|---|---|---|
| Payment success rate | `successful ÷ (successful + failed + refunded)`, excluding `pending` | Pending payments have no final outcome yet, so counting them as failures would be misleading |
| Completed order | Any status that normalises to `completed` | See problem 1 |
| Revenue | Calculated from `order_items` (quantity x unit_price x (1 - discount_pct/100)), never from `orders.total_amount` | The header total contains propagated errors and unexplained differences |

## Resolved findings

- Duplicate customers (IDs 301-310) do have orders: 33 in total (1, 6, 4, 5, 3, 2, 3, 4, 4, 1).
  Order history must be remapped to the real customer in `dim_customer`.
- The 5 negative-quantity rows all sit on orders 300, 600, 900, 1200 and 1500.
  Four orders are `completed` and one is `cancelled`.
- Orders 300, 900 and 1500: `total_amount` equals the item sum including the negative line, so the error has propagated into the order header.
- Orders 600 and 1200: `total_amount` is exactly 1,500 higher than the item sum. Cause not yet known.

## Still open

- 1,478 of 1,500 orders have a header total that matches their line items exactly.
- 7 orders have `total_amount` exactly 1,500 higher than their line items.
  Too rare to be a shipping fee; cause unknown. Handled by calculating revenue from line items.
- 15 orders have no line items at all.