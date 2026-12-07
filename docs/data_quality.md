
# Data Quality Assessment

## 1. Source Information
| Attribute | Description |
|---|---|
| Database | Supabase PostgreSQL |
| Source schema | `shop` |
| Number of source tables | 7 |
| Assessment method | SQL SELECT queries |
| Source modification | None |
## 2. Data Quality Results

The following findings were identified during the source data assessment.
| Check | Records Found |
|---|---:|
| Customers with NULL email addresses | 15 |
| Negative order totals | 1 |
| Order items with negative quantities | 5 |
| Products with missing cost prices | 5 |
| Orders with multiple payment records | 99 |
| Customers with multiple addresses | 155 |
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
## 3. Detailed Investigation Findings

### 3.1 Missing Customer Emails

- 15 customer records have NULL email addresses.
- Customer records will be retained.
- Missing email values will remain NULL in the warehouse.
- Email is treated as an optional customer attribute.

### 3.2 Negative Order Total

One order has a negative total amount.
| Attribute | Value |
|---|---|
| Order ID | 300 |
| Customer ID | 277 |
| Order status | completed |
| Order total | -5500.00 |
The order also contains an order item with a quantity of -1.

The available source information does not establish whether these values represent a return, reversal, adjustment, or incorrect transaction. The original values will therefore be preserved pending further investigation.

### 3.3 Negative Order Item Quantities

Five order-item records have a quantity of -1.
| Order Item ID | Order ID | Quantity |
|---:|---:|---:|
| 742 | 300 | -1 |
| 1491 | 600 | -1 |
| 2224 | 900 | -1 |
| 2961 | 1200 | -1 |
| 3689 | 1500 | -1 |
These records may represent returns or adjustments. However, the source data does not provide enough information to confirm their meaning.

The original quantities will be preserved and flagged for investigation rather than automatically changed.

### 3.4 Missing Product Cost Prices

Five products have NULL cost price values.

These values will remain NULL in the warehouse. They will not be replaced with zero because zero would represent an actual numeric value rather than an unknown cost.

This limitation should be considered when performing product profitability and margin analysis.

### 3.5 Multiple Payment Records

A total of 99 orders have multiple payment records.

Further inspection identified orders with different payment statuses, including successful and failed payment records.

Examples include orders 600, 900 and 1200, which have successful and failed payment attempts.

Order 1500 has a failed payment and a cancelled order status.

Multiple payment records are retained separately because they may represent different payment attempts or transaction outcomes. They should not automatically be treated as duplicate records.

### 3.6 Multiple Customer Addresses

A total of 155 customers have multiple address records.

Multiple addresses are not automatically data-quality errors. Customers may have separate billing, shipping, or other addresses.

These relationships will be retained in the warehouse.

## 4. Data Protection and Assessment Method

- Data quality investigations were performed using SQL SELECT queries.
- The source database was not modified.
- Original source values were preserved.
- No unsupported assumptions were made about the meaning of negative quantities or totals.

## 5. Transformation Strategy

The following approach will be applied during warehouse transformation:

- Preserve original source values in staging.
- Retain customers with missing optional email addresses.
- Preserve missing product cost prices as NULL.
- Flag unusual negative order totals and quantities for investigation.
- Retain successful, failed, pending, and refunded payment records.
- Preserve multiple customer addresses and payment records.
- Apply appropriate standardisation and data-quality tests in dbt.
- Avoid changing source records without verified business rules.

## 6. Conclusion

The source data contains missing values and unusual transaction values that require investigation.

The assessment also identified multiple payment records and multiple customer addresses. These are not automatically data-quality errors.

Primary key uniqueness and the tested referential integrity checks returned no violations.

The warehouse transformation process will preserve original source information while applying documented standardisation and data-quality controls.
