
{{
    config(
        materialized='table'
    )
}}

SELECT
    MD5('customer:' || customer_id::TEXT) AS customer_key,

    customer_id,
    first_name,
    last_name,
    CONCAT(first_name, ' ', last_name) AS full_name,
    email,
    phone,
    signup_date,
    is_active,
    created_at,
    updated_at

FROM {{ ref('stg_customers') }}
