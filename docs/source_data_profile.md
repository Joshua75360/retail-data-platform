# Source Data Profile

## Database Information
- Database: PostgreSQL
- Schema: shop
- Source: Supabase

## Tables and Record Counts

| Table | Number of Records |
|---|---:|
| categories | 8 |
| customers | 310 |
| addresses | 465 |
| products | 48 |
| orders | 1,500 |
| order_items | 3,651 |
| payments | 1,583 |

## Observations

- The source database contains seven tables in the `shop` schema.
- The `customers` table contains 310 records, while the `orders` table contains 1,500 records, indicating that customers can place multiple orders.
- The `order_items` table has the highest number of records at 3,651, which is expected because each order can contain multiple products.
- The `payments` table contains 1,583 records, slightly more than the 1,500 orders, which may indicate that some orders have more than one payment record.
- The `products` table contains 48 products grouped into 8 categories.
- The `addresses` table contains 465 records for 310 customers, indicating that some customers have more than one address.

## Conclusion

The source database was successfully explored and contains seven tables in the `shop` schema. The data shows 310 customers, 1,500 orders, 3,651 order items, and 1,583 payments. The relatively high number of order items and payments confirms that the database contains transaction-level retail data suitable for building a data warehouse.
