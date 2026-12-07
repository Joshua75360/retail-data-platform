
{{
    config(
        materialized='table'
    )
}}

SELECT
    MD5('product:' || product_id::TEXT) AS product_key,

    product_id,
    category_id,
    sku,
    product_name,
    unit_price,
    cost_price,
    (unit_price - cost_price) AS profit_per_unit,
    is_active,
    created_at,
    updated_at

FROM {{ ref('stg_products') }}
