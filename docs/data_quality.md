
# Data Quality Assessment

## Source Information
- Database: Supabase PostgreSQL
- Schema: shop
- Number of tables: 7

## Data Quality Results

| Check | Records Found |
|---|---:|
| Customers with missing emails | 15 |
| Negative order totals | 1 |
| Invalid order item quantities | 5 |
| Duplicate category IDs | 0 |
| Duplicate customer IDs | 0 |
| Duplicate product IDs | 0 |
| Duplicate order IDs | 0 |
| Duplicate order item IDs | 0 |
| Duplicate payment IDs | 0 |
| Addresses without customers | 0 |
| Products without categories | 0 |
| Orders without customers | 0 |
| Order items without orders | 0 |
| Order items without products | 0 |
| Payments without orders | 0 |
| Negative product prices | 0 |
| Negative payment amounts | 0 |

## Additional Observations
- 99 orders have multiple payment records.
- 155 customers have multiple addresses.
- Multiple addresses and payments are not automatically data-quality errors.

## Conclusion
The source data contains some missing and invalid values.
These records will be investigated and handled during the
warehouse transformation process.

No records were modified in the source database.




## Detailed Investigation

### Missing Customer Emails
- 15 customer records have NULL or blank email addresses.
- Customer records will be retained.
- Missing emails will remain NULL in the warehouse.

### Negative Order Total
- Order ID: 300
- Customer ID: 277
- Status: completed
- Order total: -5500.00
- Further investigation required to determine whether this
  represents a refund, reversal, or incorrect source value.

### Negative Order Item Quantities
Five records have quantity -1:
- Order item 742: Order 300
- Order item 1491: Order 600
- Order item 2224: Order 900
- Order item 2961: Order 1200
- Order item 3689: Order 1500

Further investigation is required to determine whether
these records represent returns or corrections.

### Source Data Protection
All investigations were performed using SELECT queries.
The source database was not modified.




## Investigation Findings

### Missing Customer Emails
15 customers have missing or blank email addresses.
These customer records will be retained. Missing email values
will remain NULL in the warehouse.

### Negative Order Total
Order 300 has a completed status and a negative total amount
of -5500. Its order item contains a quantity of -1.
The original values will be preserved and flagged for investigation.

### Negative Order Item Quantities
Five order-item records have a quantity of -1.
These may represent returns or other adjustments, but the
source does not provide enough information to confirm this.
The original values will be preserved and flagged.

### Multiple Payment Attempts
Orders 600, 900 and 1200 have both successful and failed
payment attempts. These records will be retained separately.
Order 1500 has a failed payment and a cancelled order status.

### Multiple Customer Addresses
155 customers have more than one address.
These records are valid relationships and will be retained.

## Transformation Strategy
- Preserve raw source data in the staging schema.
- Do not modify the source database.
- Apply cleaning and standardisation in dbt models.
- Add data-quality flags for unusual quantities and totals.
- Retain failed and successful payment attempts for analysis.
