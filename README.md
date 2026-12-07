# Retail Data Platform

An extract-load-transform pipeline for an online retail company. It copies a messy
PostgreSQL source into a separate warehouse, cleans it with dbt into a star schema,
and answers five business questions with SQL.

## Architecture

```mermaid
flowchart LR
    SRC[("Source: Supabase PostgreSQL<br/>schema shop, read-only")]
    STG[("Warehouse: staging<br/>raw copies")]
    CLEAN[("analytics_stg<br/>cleaned views")]
    INT[("analytics_int<br/>customer map")]
    REF[("analytics_ref<br/>state to region seed")]
    MART[("analytics<br/>star schema")]
    SQL["SQL analysis<br/>5 business questions"]
    ETL[("etl schema<br/>watermark + run log")]

    SRC -->|"Python extract and load<br/>full + incremental"| STG
    STG -->|dbt| CLEAN
    CLEAN --> INT
    CLEAN --> MART
    INT --> MART
    REF --> MART
    MART --> SQL
    ETL -.->|tracks| STG
```

| Layer | Schema | Built by | Contents |
|---|---|---|---|
| Staging (raw) | `staging` | Python load | Exact copies of the 7 source tables |
| Cleaned | `analytics_stg` | dbt | `stg_*` views: standardised text, flags, calculated line revenue |
| Intermediate | `analytics_int` | dbt | `int_customer_map`: merges duplicate customers |
| Reference | `analytics_ref` | dbt seed | `state_regions`: state to region |
| Analytics | `analytics` | dbt | The star schema: 3 dimensions and 2 facts |
| Metadata | `etl` | Python load | Watermarks and run log |

**Rule:** the source is only ever read. All writes go to the warehouse.

## Extraction approach: Python (Option 1)

I chose Python over Airbyte for three reasons:

1. Full control over the incremental logic. The source has future-dated timestamps,
   so the watermark needed a custom cap at the run start time.
2. More practice with logging, retries and idempotent loading in code.
3. The failure handling (permanent versus temporary errors) is fully visible and testable.

Features: full load for the small tables, incremental load (watermark on `updated_at`)
for `orders`, `order_items` and `payments`, chunked reads, `INSERT ... ON CONFLICT`
upserts, a log file in `logs/`, a run table `etl.pipeline_run_log`, and retries.

## Setup (Windows)

Prerequisites: Python 3.13, Git, a local PostgreSQL server.

```powershell
git clone https://github.com/Delight394/Incubator-Project.git
cd Incubator-Project
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env      # then fill in your values
```

Create the warehouse database once (SQL Shell / pgAdmin): `CREATE DATABASE retail_dw;`

## How to run

```powershell
python -m src.setup_warehouse     # create schemas and staging tables (safe to re-run)
python src/main.py                # extract and load into staging
python run_dbt.py build           # seed + models + tests
python -m tests.run_analysis      # run the 5 analysis queries
```

Useful helpers: `python -m tests.verify_load` (source versus staging counts, watermarks,
run log), `python -m tests.show_log`, `python -m tests.check_marts`,
`python run_dbt.py docs generate` then `python run_dbt.py docs serve --port 8080`.

## Project structure

```
retail-data-platform/
├── README.md, requirements.txt, .env.example, run_dbt.py
├── docs/            warehouse ERD, data quality report, failure demo, lineage graph
├── sql/             warehouse_ddl.sql, analysis_queries.sql
├── src/             config, db, extract, load, retry, logger, main, setup_warehouse
├── dbt_projects/    dbt project: models (staging, intermediate, marts), seeds, macros, tests
├── tests/           Python check and helper scripts (explore, verify_load, run_analysis, ...)
└── logs/            run logs (git-ignored)
```

`tests/` holds Python helper scripts. dbt's own SQL tests live in `dbt_projects/tests/`.

## Warehouse model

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
        timestamptz source_updated_at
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

**Grain.** `fact_order_items`: one row per valid order line item (one product on one order).
`fact_payments`: one row per payment attempt.

**Design decisions**

1. Revenue comes from line items, never from `orders.total_amount`. Order headers
   contain errors (7 are exactly 1,500 too high; 3 absorbed a negative-quantity line).
2. Payments are a separate fact table. Mixing attempts with order lines would multiply rows.
3. `payment_date_key` uses `created_at`, because `paid_at` is null for all failed and pending payments.
4. Dimension keys are `md5` hashes of the source ID, not row numbers, so they stay stable
   in the incremental fact. The fact computes the same hash itself, so the link to the
   dimensions is enforced by `relationships` tests, not by build order.
5. Ten customers were registered twice. Duplicate IDs map to the earliest signup,
   so lifetime value is not split.
6. The incremental fact ignores future-dated rows when finding its latest timestamp,
   so one bad date cannot make dbt skip real changes.
7. Payment success rate excludes `pending`, which has no final outcome yet.

## Reliability

- Temporary errors (connection refused, timeouts): 3 attempts, waiting 5s then 10s.
- Permanent errors (wrong password, permission denied): fail immediately with no retry.
- A pre-flight check stops the run once instead of failing on every table.
- Data and watermark commit in one transaction per table, so a failed run never
  advances the watermark and the next run resumes safely.
- If a run fails, look at: `logs/pipeline_<date>.log`, then `python -m tests.show_log`
  (the `etl.pipeline_run_log` table), then the exit code (`1` means failure).

Evidence of a deliberate failure and recovery: [docs/failure_demo.md](docs/failure_demo.md).

## Transformations and tests

dbt builds 7 staging views, 1 intermediate view, 3 dimensions, 2 facts (one incremental),
and 1 seed. There are 70 tests, including `unique`, `not_null`, `relationships` and
`accepted_values`. Two tests deliberately **warn** (5 negative-quantity lines, 7 mismatched
order totals): these are known source problems that the pipeline handles, so they are
reported without failing the build.

![Lineage graph](docs/lineage_graph.png)

## Analysis

The five questions are answered in [sql/analysis_queries.sql](sql/analysis_queries.sql),
each with a one-line interpretation. Headline results: overall payment success rate is
81.6%; the top third of customers generate 55.8% of revenue; returning customers outnumber
new ones from May onward.

## Data quality

14 problems were found and handled, each with evidence, the code that fixes it, and the test
that checks it: [docs/data_quality.md](docs/data_quality.md).

## Known limitations

- Source data ends on 23 November 2026, plus 6 test-dated orders on 13 December, so
  November and December are partial months.
- Dimensions are Type 1 (overwritten); history of a customer's city or a product's price
  is not kept.
- Customers without an email cannot be deduplicated.
- Beyond the brief, a run log table (`etl.pipeline_run_log`) records every run.