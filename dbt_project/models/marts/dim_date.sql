{{
    config(
        materialized='table'
    )
}}

WITH date_spine AS (

    SELECT
        generate_series(
            '2026-01-01'::date,
            '2026-12-31'::date,
            INTERVAL '1 day'
        )::date AS date_day

)

SELECT
    TO_CHAR(date_day, 'YYYYMMDD')::INTEGER AS date_key,
    date_day AS full_date,

    EXTRACT(DAY FROM date_day)::INTEGER AS day_of_month,
    EXTRACT(MONTH FROM date_day)::INTEGER AS month_number,
    TO_CHAR(date_day, 'Month') AS month_name,
    TO_CHAR(date_day, 'Mon') AS month_short_name,

    EXTRACT(QUARTER FROM date_day)::INTEGER AS quarter_number,

    EXTRACT(YEAR FROM date_day)::INTEGER AS year_number,

    EXTRACT(WEEK FROM date_day)::INTEGER AS week_number,

    EXTRACT(DOW FROM date_day)::INTEGER AS day_of_week,
    TO_CHAR(date_day, 'Day') AS day_name,

    CASE
        WHEN EXTRACT(DOW FROM date_day) IN (0, 6)
        THEN TRUE
        ELSE FALSE
    END AS is_weekend

FROM date_spine
