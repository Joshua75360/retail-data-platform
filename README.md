# Retail Data Engineering Platform
## 1. Project Overview

This project implements an end-to-end retail data engineering platform using Python, PostgreSQL, and dbt.

The platform extracts retail data from a source PostgreSQL database, loads it into a local PostgreSQL warehouse, performs incremental data ingestion, and transforms the data into analytical fact and dimension tables.

The project demonstrates practical data engineering concepts, including:

- Python-based ETL development
- Full and incremental data extraction
- Batch processing and pagination
- PostgreSQL data warehousing
- UPSERT and idempotent loading
- Watermark management
- Retry and error handling
- Pipeline execution monitoring
- dbt transformations and dimensional modelling
- Data quality testing
- SQL analytical reporting
- Technical documentation and version control

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data extraction, loading, and pipeline orchestration |
| PostgreSQL | Source database and data warehouse |
| psycopg2 | PostgreSQL connectivity and database operations |
| dbt Core | SQL transformations, testing, and documentation |
| dbt-postgres | PostgreSQL adapter for dbt |
| Git and GitHub | Version control and project hosting |
| PowerShell | Command-line execution |
| VS Code | Development environment |

## 3. Project Architecture

The platform follows this workflow:

1. Extract retail data from the source database.
2. Load extracted records into PostgreSQL staging tables.
3. Perform incremental extraction using timestamps and watermarks.
4. Load records in manageable batches using UPSERT.
5. Track pipeline and table-level execution history.
6. Transform staging data using dbt.
7. Build analytical fact and dimension tables.
8. Validate models using dbt tests.
9. Analyse business performance using SQL queries.

### Architecture Flow

```text
Source PostgreSQL Database
          |
          v
    Python ETL Pipeline
          |
          v
  Incremental Extraction
          |
          v
   Batch Processing
          |
          v
 PostgreSQL Data Warehouse
          |
          v
     Staging Schema
          |
          v
     dbt Staging Models
          |
          v
      dbt Marts
          |
          v
  Fact and Dimension Tables
          |
          v
  dbt Tests and SQL Analysis
          |
          v
    Analytical Reporting
```

## 4. Database Structure

The project uses two PostgreSQL databases:

### Source database

The source retail data is stored in the `shop` schema of the Supabase PostgreSQL database.

### Local data warehouse

The local PostgreSQL warehouse is named `retail_dw`.

It contains the following schemas:

| Schema | Purpose |
|---|---|
| `staging` | Stores data extracted and loaded by the Python ETL pipeline |
| `dbt_build` | Stores dbt-generated staging views and analytical tables |

### Source and staging table record counts

The following record counts were verified in the project databases:

| Table | Records |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |

### dbt staging models

Seven dbt staging models prepare source data for analytical transformations:

- `stg_categories`
- `stg_customers`
- `stg_addresses`
- `stg_products`
- `stg_orders`
- `stg_order_items`
- `stg_payments`


### Warehouse Entity Relationship Diagram

The following diagram shows the logical star-schema relationships
implemented in the dbt analytical models.

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_ORDERS : customer_key
    DIM_DATE ||--o{ FACT_ORDERS : date_key

    FACT_ORDERS ||--o{ FACT_ORDER_ITEMS : order_id
    FACT_ORDERS ||--o{ FACT_PAYMENTS : order_id

    DIM_PRODUCT ||--o{ FACT_ORDER_ITEMS : product_key
    DIM_DATE ||--o{ FACT_ORDER_ITEMS : date_key

    DIM_PAYMENT_METHOD ||--o{ FACT_PAYMENTS : payment_method_key
    DIM_DATE o|--o{ FACT_PAYMENTS : payment_date_key
```

For the detailed model columns, grain descriptions, and design decisions,
see [`docs/warehouse_erd.md`](docs/warehouse_erd.md).


## 5. Incremental ETL Pipeline

The Python pipeline supports incremental extraction and loading for five transactional tables:

- customers
- addresses
- orders
- order_items
- payments

Categories and products are reference tables handled through full extraction and loading.

### Incremental extraction

The incremental extraction process uses:

- `updated_at` timestamps
- A consistent upper extraction boundary
- Keyset pagination
- Batch processing with a configured batch size of 500 records
- Primary-key ordering to support pagination

### Watermark management

The table `staging.etl_watermarks` stores the last successfully processed timestamp for each incremental table.

Watermarks advance only after all extracted chunks for the corresponding table have been processed successfully.

### Idempotent loading

The pipeline uses PostgreSQL UPSERT operations with `ON CONFLICT` to insert new records and update existing records.

This supports safe reprocessing when previously committed chunks must be extracted again after a failure.

### Retry and failure handling

The pipeline implements database connection retries, with three attempts and a five-second delay between failed attempts.

Database errors are logged, and failed table processing triggers transaction rollback for uncommitted work.

### Pipeline execution history

Two tables provide execution monitoring:

- `staging.pipeline_run_log`
- `staging.pipeline_table_run_log`

The logs capture pipeline-level and table-level execution status, timestamps, row counts, and error messages.

### Incremental pipeline reliability validation

The following behaviours have been tested:

| Test | Validation |
|---|---|
| Connection retry | Three attempts and five-second retry delay |
| Incremental extraction | Timestamp-based extraction for five tables |
| Pagination | 3,651 order items extracted in eight chunks, with a maximum chunk size of 500 |
| Idempotency | Repeated loading of 27 order items without increasing the record count |
| Pipeline run history | Successful and failed executions recorded |
| Failure logging | Simulated extraction failure recorded with its error message |
| Recovery rerun | Successful pipeline execution after a failed run |
| Partial-chunk recovery pattern | Isolated test confirmed committed records survive failure and UPSERT prevents duplicates |
| Watermark protection pattern | Isolated test confirmed the watermark remains unchanged after failure and advances after successful retry |

**Testing qualification:** The partial-chunk recovery test used a dedicated test schema. It validates the UPSERT and transaction recovery pattern, not a simulated failure inside the complete production pipeline.

**Selected ingestion approach: Python.**

Python was selected because it provides direct control over extraction,
batch processing, incremental watermarks, UPSERT operations, retry handling,
error logging, and recovery testing. The pipeline uses `psycopg2` to connect
to PostgreSQL and `python-dotenv` to load database connection settings.


## 6. dbt Transformations and Dimensional Modelling

The dbt project contains 15 models.

### Dimension tables

| Model | Description |
|---|---|
| `dim_customer` | Customer information |
| `dim_product` | Product information |
| `dim_category` | Product category information |
| `dim_date` | Calendar attributes for 2026 |
| `dim_payment_method` | Distinct payment methods |

### Fact tables

| Model | Description |
|---|---|
| `fact_orders` | Order-level information and standardized order statuses |
| `fact_order_items` | Item quantities, gross sales, discounts, and net sales |
| `fact_payments` | Payment transactions and payment-status amounts |

### Dimensional modelling results

| Model | Records |
|---|---:|
| dim_customer | 310 |
| dim_product | 48 |
| dim_category | 8 |
| dim_date | 365 |
| dim_payment_method | 5 |
| fact_orders | 1,500 |
| fact_order_items | 3,651 |
| fact_payments | 1,583 |

The models include surrogate keys, standardized order statuses, and calculated sales measures.

## 7. Data Quality and Testing

dbt tests validate model integrity and important data quality rules.

The tests include:

- Primary-key uniqueness
- Required field validation
- Accepted values
- Foreign-key relationships
- Referential integrity
- Model-specific business rules

### Latest verified dbt test results

| Validation | Result |
|---|---:|
| dbt models | 15 |
| dbt data tests | 82 passed |
| Warnings | 0 |
| Errors | 0 |
| Skipped tests | 0 |
| dbt sources | 7 |

The full dbt test execution completed successfully.

## 8. Source Data Quality Findings

Source data profiling identified several issues requiring consideration during analytical modelling.

| Finding | Observed records |
|---|---:|
| Customers with missing email addresses | 15 |
| Orders with negative total amounts | 1 |
| Order items with invalid negative quantities | 5 |
| Orders with multiple payment records | 99 |
| Customers with multiple addresses | 155 |
| Products with missing cost prices | 5 |

Additional reconciliation identified seven orders with a difference of ₦1,500 between their recorded order totals and calculated net item totals.

These findings are documented rather than silently corrected. Missing values are not replaced with invented values, and business assumptions require validation before changing source records.

## 9. SQL Analytical Queries

The project includes five SQL analytical queries covering:

1. Monthly completed-order revenue and month-over-month comparisons.
2. Top five products by category.
3. Customer lifetime value and customer segmentation.
4. Payment success rates by payment method.
5. New and returning customer analysis.

These queries demonstrate the use of SQL joins, aggregations, common table expressions, window functions, and analytical calculations.

## 10. Project Documentation

Technical documentation is maintained in the `docs` directory.

| File | Description |
|---|---|
| `docs/source_data_profile.md` | Source data profiling |
| `docs/data_quality.md` | Data quality findings |
| `docs/warehouse_erd.md` | Warehouse entity relationship diagram |

The dbt documentation also provides model descriptions, metadata, and lineage.

## 11. Running the Project

Run the following commands from the project root in Windows PowerShell.

### Activate the virtual environment

```powershell
.\.venv-dbt\Scripts\Activate.ps1
```

### Run the full ETL entry point

```powershell
python .\src\main.py
```

### Run the incremental pipeline

```powershell
python .\src\incremental_pipeline.py
```

### Run dbt staging models

```powershell
dbt run --project-dir .\dbt_project --select path:models/staging
```

### Run all dbt models

```powershell
dbt run --project-dir .\dbt_project
```

### Run all dbt tests

```powershell
dbt test --project-dir .\dbt_project
```

### Generate dbt documentation

```powershell
dbt docs generate --project-dir .\dbt_project
```

### Serve dbt documentation

```powershell
dbt docs serve --project-dir .\dbt_project
```

The local documentation server is available at:

`http://localhost:8080`

## 12. Project Skills Demonstrated

- Python ETL development
- Incremental data engineering
- PostgreSQL database management
- SQL query development
- Batch processing and pagination
- UPSERT and idempotent data loading
- Transaction management
- Watermark-based extraction
- Retry and error handling
- Pipeline monitoring and logging
- dbt transformations
- Dimensional modelling
- Data quality testing
- Data profiling and reconciliation
- Git and GitHub version control
- Technical documentation

## 13. Project Status

The project includes a working Python ETL implementation, incremental extraction and loading, PostgreSQL staging tables, pipeline execution logging, dbt staging and analytical models, SQL analysis, and technical documentation.

The latest recorded dbt validation completed with 15 models and 82 passing data tests.

Incremental pipeline execution, failure logging, recovery reruns, idempotency, and an isolated partial-chunk recovery pattern have also been tested.

Outstanding work includes final documentation review, remaining capstone requirement verification, and final project presentation.
