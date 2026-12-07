
{{
    config(
        materialized='incremental',
        unique_key='order_id',
        incremental_strategy='delete+insert'
    )
}}

SELECT
    o.order_id,

    -- Customer dimension key and original business ID
    dc.customer_key,
    o.customer_id,

    o.shipping_address_id,

    -- Date dimension key and original order date
    dd.date_key,
    o.order_date,
    CAST(o.order_date AS DATE) AS order_date_key,

    -- Original and standardised order status
    o.status AS original_order_status,
    COALESCE(
        osm.standardized_status,
        LOWER(TRIM(o.status))
    ) AS order_status,

    o.total_amount,

    o.created_at,
    o.updated_at

FROM {{ ref('stg_orders') }} AS o

LEFT JOIN {{ ref('dim_customer') }} AS dc
    ON o.customer_id = dc.customer_id

LEFT JOIN {{ ref('dim_date') }} AS dd
    ON CAST(o.order_date AS DATE) = dd.full_date

LEFT JOIN {{ ref('order_status_mapping') }} AS osm
    ON LOWER(TRIM(o.status)) = LOWER(TRIM(osm.source_status))

{% if is_incremental() %}

WHERE
    o.updated_at IS NULL
    OR o.updated_at >= (
        SELECT COALESCE(
            MAX(updated_at),
            '1900-01-01'::TIMESTAMPTZ
        )
        FROM {{ this }}
    )

{% endif %}
