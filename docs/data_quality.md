# Data Quality Report

Source: Supabase PostgreSQL, schema `shop` (read-only).
Profiled with `tests/explore.py` on 2026-12-05; verified with the dbt tests listed below.

## Summary

| Metric | Value |
|---|---|
| Tables profiled | 7 |
| Problems documented | 14 |
| Expected nulls (not defects) | 2 columns |
| Open questions | 2 |
| dbt tests | 70 (68 pass, 2 deliberate warnings for known source problems) |

## Problems found

| # | Table | Problem | Evidence | Impact | How handled | Implemented in | Verified by |
|---|-------|---------|----------|--------|-------------|----------------|-------------|
| 1 | orders | Status spelled three ways | `completed` 822, `Completed` 69, `COMPLETE` 68 (959 completed) | Status filters miss rows | Lower-case, trim, map `complete` to `completed` | `stg_orders` | `accepted_values` on `status` (6 values) |
| 2 | customers | Same person registered twice | 10 email pairs; duplicate IDs 301-310; 33 orders attached | Lifetime value and new/returning counts split across two IDs | Earliest signup survives; duplicates map to it | `int_customer_map`, `dim_customer` | `dim_customer` has 300 rows; `unique` on `customer_id`, `customer_key`, `email` |
| 3 | customers | Name casing inconsistent | `ADEBAYO` vs `Adebayo` | Hard to spot duplicates | `initcap(trim())` | `stg_customers` | Manual check of IDs 35 and 302 |
| 4 | customers | Email casing inconsistent | `FUNKE.OKONKWO34@EXAMPLE.COM` | Same email looks different | `lower(trim())` | `stg_customers` | `unique` on `dim_customer.email` |
| 5 | customers | Missing email | 15 nulls | Cannot be matched for deduplication | Rows kept; blank becomes null; each stays its own customer | `stg_customers`, `int_customer_map` | Row counts reconcile |
| 6 | customers | Missing phone | 12 nulls | Phone is not used in analysis | Kept as null | none | n/a |
| 7 | order_items | Negative quantity | 5 lines (quantity = -1) on orders 300, 600, 900, 1200, 1500 | Revenue understated | Flagged in staging, excluded from the fact table | `stg_order_items.is_valid_quantity`, `fact_order_items` | `assert_no_invalid_quantity_in_fact` (error); `warn_source_negative_quantity` (warn, 5 rows) |
| 8 | addresses | `postal_code` entirely null | 465 of 465 | Column is useless | Dropped | `stg_addresses` | n/a |
| 9 | products | Missing `cost_price` | 5 of 48 | Margin cannot be computed for them | Kept as null; documented | `stg_products` | n/a |
| 10 | orders, order_items | Future-dated `updated_at` | 15 `order_items` rows after the run date (latest 2026-12-13) | A watermark from `max(updated_at)` would skip real changes | Python cap at run start; dbt incremental filter ignores future rows | `src/load.py`, `fact_order_items` | Run 1 read 3,636 of 3,651 `order_items`; staging still matches the source |
| 11 | orders | Negative `total_amount` | Order 300 = -5,500 (copy of its only bad line) | Header totals unusable | Revenue calculated from `order_items` | `stg_order_items.line_revenue` | `assert_fact_revenue_matches_staging` |
| 12 | orders | Header total disagrees with line items | 7 orders (200, 400, ... 1400), each exactly +1,500 | Header-based revenue overstated | Revenue calculated from line items, never from the header | `fact_order_items` | `warn_order_total_mismatch` (warn, 7 rows) |
| 13 | orders | Completed or shipped orders with no lines | 15 orders (13 completed, 2 shipped), all `total_amount = 0` | Inflate order counts | Excluded naturally from the line-item fact | `fact_order_items` | `tests/final_checks.py` |
| 14 | orders | Order dates after the data otherwise ends | 6 orders, all dated 2026-12-13; every other order is on or before 2026-11-23 | December totals contain only test-dated rows | Kept as test data; November and December flagged as partial in the analysis | none | `tests/final_checks.py` |

## Nulls that are expected (not defects)

| Table | Column | Count | Why this is correct |
|---|---|---|---|
| payments | `transaction_ref` | 85 | Equals the 85 `pending` payments; no transaction exists yet |
| payments | `paid_at` | 302 | Equals 217 `failed` + 85 `pending`; unpaid payments have no paid time |

## Business definitions

| Metric | Definition | Reason |
|---|---|---|
| Revenue | `quantity x unit_price x (1 - discount_pct/100)` from `order_items`, never from `orders.total_amount` | Order headers contain propagated errors (problems 11, 12) |
| Analysis revenue | Revenue excluding `cancelled` and `refunded` orders | Money kept or expected; pending and processing orders count as expected revenue |
| Lifetime value | Sum of analysis revenue per customer, after merging duplicates | Same definition, so totals reconcile |
| Customer tier | `NTILE(3)` on lifetime value: Gold, Silver, Bronze | Relative tiers adapt as data grows |
| Payment success rate | `successful / (successful + failed + refunded)`; `pending` excluded | Pending payments have no final outcome yet |
| New vs returning | New in the month of a customer's first counted order; returning afterwards | Uses the same revenue definition |
| Completed order | Any status that normalises to `completed` | See problem 1 |

## Results of the cleaning

- Customers: 310 in staging, 300 in `dim_customer` (10 duplicates merged).
- Order lines: 3,651 in staging, 3,646 in `fact_order_items` (5 negative-quantity lines excluded).
- Revenue reconciles: `fact_order_items` and valid staging lines both total 72,609,000.00.
- Customer 35 (Adebayo Abubakar) now carries the orders of both IDs 35 and 302: 9 of their 10 orders are in the fact table, and the 10th (order 213) is an empty completed order (problem 13).

## Known limitations

- January (7 customers), November (data ends 23 Nov) and December (6 test-dated orders) are partial months; their month-on-month changes are not meaningful.
- Customers with no email cannot be deduplicated.
- Dimensions are Type 1 (overwritten); history of a customer's city or a product's price is not kept.

## Open questions

- What causes the exact +1,500 difference on 7 order headers? It looks deliberately planted, and the source team would need to confirm.
- Are the 15 empty completed or shipped orders real orders that lost their lines upstream? Needs the source system owner.