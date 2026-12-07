
{{
    config(
        materialized='table'
    )
}}

SELECT
    p.payment_id,
    p.order_id,

    -- Dimension keys
    fo.customer_key,
    dpm.payment_method_key,
    dd.date_key AS payment_date_key,

    -- Original payment details
    p.payment_method,
    p.payment_status,
    p.amount,

    p.transaction_ref,
    p.paid_at,
    p.created_at,
    p.updated_at,

    -- Amount recorded for successful payments
    CASE
        WHEN p.payment_status = 'successful'
        THEN p.amount
        ELSE 0
    END AS successful_payment_amount,

    -- Amount recorded for refunded transactions
    CASE
        WHEN p.payment_status = 'refunded'
        THEN p.amount
        ELSE 0
    END AS refunded_record_amount

FROM {{ ref('stg_payments') }} AS p

LEFT JOIN {{ ref('fact_orders') }} AS fo
    ON p.order_id = fo.order_id

LEFT JOIN {{ ref('dim_payment_method') }} AS dpm
    ON LOWER(TRIM(p.payment_method)) =
       LOWER(TRIM(dpm.payment_method))

LEFT JOIN {{ ref('dim_date') }} AS dd
    ON CAST(p.paid_at AS DATE) = dd.full_date
