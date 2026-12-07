
{{
    config(
        materialized='table'
    )
}}

SELECT DISTINCT
    MD5(
        'payment_method:' || LOWER(TRIM(payment_method))
    ) AS payment_method_key,

    payment_method

FROM {{ ref('stg_payments') }}

WHERE payment_method IS NOT NULL
