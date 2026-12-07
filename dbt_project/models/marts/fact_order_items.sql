
{{
    config(
        materialized='table'
    )
}}

SELECT
    oi.order_item_id,

    -- Order and dimension keys
    oi.order_id,
    fo.customer_key,
    dp.product_key,
    fo.date_key,

    -- Original business identifiers
    oi.product_id,

    -- Quantity and pricing
    oi.quantity,
    oi.unit_price,
    oi.discount_pct,

    -- Gross sales before discount
    (oi.quantity * oi.unit_price) AS gross_sales,

    -- Discount amount
    (
        oi.quantity
        * oi.unit_price
        * oi.discount_pct / 100.0
    ) AS discount_amount,

    -- Net sales after discount
    (
        oi.quantity
        * oi.unit_price
        * (1 - oi.discount_pct / 100.0)
    ) AS net_sales,

    oi.created_at,
    oi.updated_at

FROM {{ ref('stg_order_items') }} AS oi

LEFT JOIN {{ ref('fact_orders') }} AS fo
    ON oi.order_id = fo.order_id

LEFT JOIN {{ ref('dim_product') }} AS dp
    ON oi.product_id = dp.product_id
