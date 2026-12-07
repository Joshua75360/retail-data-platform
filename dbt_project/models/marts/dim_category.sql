
{{
    config(
        materialized='table'
    )
}}

SELECT
    MD5('category:' || category_id::TEXT) AS category_key,

    category_id,
    category_name,
    description,
    created_at,
    updated_at

FROM {{ ref('stg_categories') }}
