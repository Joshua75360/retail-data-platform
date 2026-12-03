
# Retail Data Warehouse — Entity Relationship Diagram

## 1. Architecture

The data warehouse follows a star schema design.

The source data is extracted from the Supabase PostgreSQL
database and loaded into the local PostgreSQL staging schema.

The staging data is transformed using dbt into analytical
fact and dimension tables.

## 2. Star Schema

```mermaid
erDiagram

    DIM_CUSTOMER ||--o{ FACT_ORDER_ITEMS : places
    DIM_PRODUCT ||--o{ FACT_ORDER_ITEMS : contains
    DIM_DATE ||--o{ FACT_ORDER_ITEMS : records

    DIM_CUSTOMER ||--o{ FACT_PAYMENTS : makes
    DIM_DATE ||--o{ FACT_PAYMENTS : records
    DIM_PAYMENT_METHOD ||--o{ FACT_PAYMENTS : uses

    DIM_CUSTOMER {
        integer customer_key PK
        integer customer_id
        string first_name
        string last_name
        string email
        string phone
        date signup_date
        boolean is_active
    }

    DIM_PRODUCT {
        integer product_key PK
        integer product_id
        integer category_id
        string category_name
        string product_name
        string sku
        decimal unit_price
        decimal cost_price
        boolean is_active
    }

    DIM_DATE {
        integer date_key PK
        date full_date
        integer day
        integer month
        string month_name
        integer quarter
        integer year
    }

    DIM_PAYMENT_METHOD {
        integer payment_method_key PK
        string payment_method
    }

    FACT_ORDER_ITEMS {
        bigint order_item_id
        integer order_id
        integer customer_key FK
        integer product_key FK
        integer date_key FK
        integer quantity
        decimal unit_price
        decimal discount_pct
        decimal sales_amount
    }

    FACT_PAYMENTS {
        bigint payment_id
        integer order_id
        integer customer_key FK
        integer date_key FK
        integer payment_method_key FK
        string payment_status
        decimal amount
    }
```

## 3. Fact Table Grain

### fact_order_items
One record represents one product line within an order.

### fact_payments
One record represents one payment attempt, whether successful or failed.

## 4. Dimension Tables

- dim_customer: Customer descriptive information.
- dim_product: Product and category information.
- dim_date: Calendar attributes for reporting.
- dim_payment_method: Available payment methods.

## 5. Design Decisions

1. Surrogate keys are used in dimension tables.
2. Source IDs are retained as business identifiers.
3. Payment attempts are stored separately from order items.
4. Multiple addresses and payment attempts are preserved.
5. Data-quality issues are handled during transformation.
6. The source database remains read-only.



