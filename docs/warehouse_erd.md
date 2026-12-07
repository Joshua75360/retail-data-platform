
# Retail Data Warehouse - Entity Relationship Diagram

## 1. Architecture

The retail data warehouse follows a dimensional modelling approach
with a staging layer and an analytics layer.

1. Source data is extracted from the Supabase PostgreSQL database.
2. Python ETL loads source data into the local PostgreSQL `staging` schema.
3. dbt transforms staging data into analytical dimensions and fact tables.
4. The resulting models are stored in the `dbt_build` schema for reporting and analysis.

The source database is treated as read-only.

## 2. Analytical Data Model

The analytics layer contains five dimension models and three fact models.

The following diagram represents the logical relationships implemented
through dbt model joins and shared business identifiers. These relationships
do not represent declared physical PostgreSQL foreign-key constraints.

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

    DIM_CUSTOMER {
        text customer_key
        bigint customer_id
        text first_name
        text last_name
        text full_name
        text email
        text phone
        date signup_date
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    DIM_PRODUCT {
        text product_key
        bigint product_id
        integer category_id
        text sku
        text product_name
        numeric unit_price
        numeric cost_price
        numeric profit_per_unit
        boolean is_active
        timestamptz created_at
        timestamptz updated_at
    }

    DIM_CATEGORY {
        text category_key
        integer category_id
        text category_name
        text description
        timestamptz created_at
        timestamptz updated_at
    }

    DIM_DATE {
        integer date_key
        date full_date
        integer day_of_month
        integer month_number
        text month_name
        text month_short_name
        integer quarter_number
        integer year_number
        integer week_number
        integer day_of_week
        text day_name
        boolean is_weekend
    }

    DIM_PAYMENT_METHOD {
        text payment_method_key
        text payment_method
    }

    FACT_ORDERS {
        bigint order_id
        text customer_key
        bigint customer_id
        bigint shipping_address_id
        integer date_key
        timestamptz order_date
        date order_date_key
        text original_order_status
        varchar order_status
        numeric total_amount
        timestamptz created_at
        timestamptz updated_at
    }

    FACT_ORDER_ITEMS {
        bigint order_item_id
        bigint order_id
        text customer_key
        text product_key
        integer date_key
        bigint product_id
        integer quantity
        numeric unit_price
        numeric discount_pct
        numeric gross_sales
        numeric discount_amount
        numeric net_sales
        timestamptz created_at
        timestamptz updated_at
    }

    FACT_PAYMENTS {
        bigint payment_id
        bigint order_id
        text customer_key
        text payment_method_key
        integer payment_date_key
        text payment_method
        text payment_status
        numeric amount
        text transaction_ref
        timestamptz paid_at
        timestamptz created_at
        timestamptz updated_at
        numeric successful_payment_amount
        numeric refunded_record_amount
    }
```

### Category relationship

`dim_product` contains the source `category_id`, while `dim_category`
contains the corresponding category business identifier.

These columns provide a logical relationship between products and categories.
The current `dim_product` SQL model does not generate a `category_key`
or directly join to `dim_category`.

## 3. Fact Table Grain

### fact_orders

One record represents one customer order.

The model retains the source order identifier, customer identifier,
shipping address identifier, order date, original status,
standardised status and order total.

The model joins to `dim_customer` and `dim_date`.

It uses incremental materialisation with `order_id` as its unique key
and the `delete+insert` incremental strategy.

### fact_order_items

One record represents one product line within an order.

The model contains quantity, unit price, discount percentage,
gross sales, discount amount and net sales.

It obtains customer and date keys through `fact_orders`,
and product keys through `dim_product`.

### fact_payments

One record represents one payment record, whether successful,
failed, pending or refunded.

The model obtains the customer key through `fact_orders`,
the payment method key through `dim_payment_method`,
and the payment date key through `dim_date`.

Payment records are retained separately because an order can have
multiple payment records.

## 4. Dimension Tables

- **dim_customer:** Customer descriptive information and customer surrogate key.
- **dim_product:** Product descriptive information, pricing and category business identifier.
- **dim_category:** Product category identifiers and descriptive information.
- **dim_date:** Calendar attributes used for date-based reporting.
- **dim_payment_method:** Payment method descriptions and surrogate key.

The current date dimension is generated for the 2026 calendar year,
covering 1 January to 31 December 2026.

## 5. Key Design Decisions

1. Customer, product, category and payment-method surrogate keys
   are generated as 32-character MD5 text values.
2. The date dimension uses an integer `date_key` in YYYYMMDD format.
3. Original source identifiers are retained as business identifiers.
4. Fact models use dimension keys to support analytical joins.
5. Payment records are stored separately from order items and orders.
6. Multiple addresses and payment records are preserved.
7. `payment_date_key` can be NULL when the source payment has no
   `paid_at` timestamp.
8. The `fact_orders` model is incremental and uses `order_id`
   as its unique key.
9. The `order_status_mapping` seed standardises source order statuses.
10. PostgreSQL physical primary-key and foreign-key constraints
    are not declared on these dbt-built tables; logical relationships
    are validated through dbt tests where configured.
11. The source database is not modified by warehouse transformations.
12. The date dimension currently covers only the 2026 calendar year.
13. The category relationship uses `category_id` as a shared business
    identifier rather than a generated `category_key` in `dim_product`.

## 6. Model Coverage

| Layer | Models | Count |
|---|---|---:|
| Staging | 7 staging models | 7 |
| Dimensions | dim_customer, dim_product, dim_category, dim_date, dim_payment_method | 5 |
| Facts | fact_orders, fact_order_items, fact_payments | 3 |
| **Total dbt models** | | **15** |

The dbt project also includes the `order_status_mapping` seed
and automated data tests.
