
# Source Data Profile

## 1. Database Information

| Property | Details |
|---|---|
| Database type | PostgreSQL |
| Source platform | Supabase |
| Source schema | `shop` |
| Number of source tables | 7 |

The source database contains the retail application's operational data.
The Python ETL pipeline extracts records from the source tables and loads
them into the local PostgreSQL data warehouse.

## 2. Tables and Record Counts

The following record counts were obtained during source data profiling.

| Table | Number of Records |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |
| **Total** | **7,565** |

## 3. Data Structure and Observations

- The source database contains seven tables in the `shop` schema.
- The `customers` table contains 310 customer records.
- The `addresses` table contains 465 records. Further profiling confirmed that 155 customers have multiple addresses.
- The `products` table contains 48 product records, while the `categories` table contains 8 category records.
- The `orders` table contains 1,500 order records.
- The `order_items` table contains 3,651 records, representing individual product items associated with orders.
- The `payments` table contains 1,583 payment records. Further profiling confirmed that 99 orders have multiple payment records.

## 4. Data Quality Observations

Initial data quality profiling identified the following conditions:

| Finding | Records Affected |
|---|---:|
| Customers with NULL email addresses | 15 |
| Orders with negative total amounts | 1 |
| Order items with negative quantities | 5 |
| Products with NULL cost prices | 5 |
| Orders with multiple payment records | 99 |
| Customers with multiple addresses | 155 |

These findings were documented for appropriate handling during
warehouse transformation and reporting.

NULL values and multiple related records are preserved where appropriate
rather than being automatically replaced or discarded.

See `docs/data_quality.md` for the detailed data quality assessment.

## 5. Conclusion

The source database contains 7,565 records across seven PostgreSQL tables
in the `shop` schema.

The data includes customer, address, product, category, order,
order-item and payment information. The identified relationships and
data quality conditions provide the basis for the Python ETL pipeline,
dbt transformations and analytical warehouse models.

The source database is treated as read-only during the extraction process.
