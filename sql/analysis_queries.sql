
-- ============================================================
-- RETAIL DATA PLATFORM
-- BUSINESS ANALYSIS QUERIES
-- ============================================================


-- ============================================================
-- QUERY 1: MONTHLY REVENUE VS PREVIOUS MONTH
-- Uses a CTE and LAG() window function.
-- Revenue is based on completed orders only.
-- ============================================================

WITH monthly_revenue AS (
    SELECT
        dd.year_number,
        dd.month_number,
        dd.month_name,
        SUM(foi.net_sales) AS monthly_revenue
    FROM dbt_build.fact_order_items AS foi
    INNER JOIN dbt_build.fact_orders AS fo
        ON foi.order_id = fo.order_id
    INNER JOIN dbt_build.dim_date AS dd
        ON fo.date_key = dd.date_key
    WHERE fo.order_status = 'completed'
    GROUP BY
        dd.year_number,
        dd.month_number,
        dd.month_name
),

revenue_comparison AS (
    SELECT
        year_number,
        month_number,
        month_name,
        monthly_revenue,
        LAG(monthly_revenue) OVER (
            ORDER BY year_number, month_number
        ) AS previous_month_revenue
    FROM monthly_revenue
)

SELECT
    year_number,
    month_number,
    month_name,
    monthly_revenue,
    previous_month_revenue,
    monthly_revenue - previous_month_revenue
        AS revenue_difference,
    CASE
        WHEN previous_month_revenue IS NULL THEN NULL
        WHEN previous_month_revenue = 0 THEN NULL
        ELSE ROUND(
            (
                (monthly_revenue - previous_month_revenue)
                / previous_month_revenue
            ) * 100,
            2
        )
    END AS revenue_growth_percentage
FROM revenue_comparison
ORDER BY year_number, month_number;


-- ============================================================
-- QUERY 2: TOP 5 PRODUCTS BY REVENUE WITHIN EACH CATEGORY
-- Uses ROW_NUMBER() to rank products within each category.
-- Revenue includes completed orders only.
-- ============================================================

WITH product_revenue AS (
    SELECT
        dc.category_name,
        dp.product_id,
        dp.product_name,
        COALESCE(
            SUM(
                CASE
                    WHEN fo.order_id IS NOT NULL
                    THEN foi.net_sales
                    ELSE 0
                END
            ),
            0
        ) AS total_revenue
    FROM dbt_build.dim_product AS dp
    INNER JOIN dbt_build.dim_category AS dc
        ON dp.category_id = dc.category_id
    LEFT JOIN dbt_build.fact_order_items AS foi
        ON dp.product_id = foi.product_id
    LEFT JOIN dbt_build.fact_orders AS fo
        ON foi.order_id = fo.order_id
       AND fo.order_status = 'completed'
    GROUP BY
        dc.category_name,
        dp.product_id,
        dp.product_name
),

ranked_products AS (
    SELECT
        category_name,
        product_id,
        product_name,
        total_revenue,
        ROW_NUMBER() OVER (
            PARTITION BY category_name
            ORDER BY total_revenue DESC, product_id
        ) AS product_rank
    FROM product_revenue
)

SELECT
    category_name,
    product_id,
    product_name,
    total_revenue,
    product_rank
FROM ranked_products
WHERE product_rank <= 5
ORDER BY category_name, product_rank;


-- ============================================================
-- QUERY 3: CUSTOMER LIFETIME VALUE AND CUSTOMER TIERS
-- Calculates completed-order lifetime revenue per customer.
-- NTILE(3) assigns Gold, Silver and Bronze tiers.
-- ============================================================

WITH customer_lifetime_value AS (
    SELECT
        dc.customer_key,
        dc.customer_id,
        dc.full_name,
        COALESCE(SUM(foi.net_sales), 0) AS lifetime_value
    FROM dbt_build.dim_customer AS dc
    INNER JOIN dbt_build.fact_orders AS fo
        ON dc.customer_key = fo.customer_key
    INNER JOIN dbt_build.fact_order_items AS foi
        ON fo.order_id = foi.order_id
    WHERE fo.order_status = 'completed'
    GROUP BY
        dc.customer_key,
        dc.customer_id,
        dc.full_name
),

customer_ranking AS (
    SELECT
        customer_key,
        customer_id,
        full_name,
        lifetime_value,
        NTILE(3) OVER (
            ORDER BY lifetime_value DESC
        ) AS customer_tier_number
    FROM customer_lifetime_value
)

SELECT
    customer_id,
    full_name,
    lifetime_value,
    CASE
        WHEN customer_tier_number = 1 THEN 'Gold'
        WHEN customer_tier_number = 2 THEN 'Silver'
        ELSE 'Bronze'
    END AS customer_tier
FROM customer_ranking
ORDER BY lifetime_value DESC;


-- ============================================================
-- QUERY 4: PAYMENT SUCCESS RATE BY PAYMENT METHOD
-- Calculates successful payment attempts as a percentage
-- of all recorded payment attempts for each method.
-- ============================================================

SELECT
    payment_method,
    COUNT(*) AS total_payment_attempts,
    COUNT(*) FILTER (
        WHERE payment_status = 'successful'
    ) AS successful_payments,
    COUNT(*) FILTER (
        WHERE payment_status = 'failed'
    ) AS failed_payments,
    COUNT(*) FILTER (
        WHERE payment_status = 'pending'
    ) AS pending_payments,
    COUNT(*) FILTER (
        WHERE payment_status = 'refunded'
    ) AS refunded_payments,
    ROUND(
        (
            COUNT(*) FILTER (
                WHERE payment_status = 'successful'
            )::NUMERIC
            / NULLIF(COUNT(*), 0)
        ) * 100,
        2
    ) AS success_rate_percentage
FROM dbt_build.fact_payments
GROUP BY payment_method
ORDER BY success_rate_percentage DESC;


-- ============================================================
-- QUERY 5: NEW VS RETURNING CUSTOMERS EACH MONTH
-- A new customer is counted in their first order month.
-- A returning customer is counted in later active months.
-- ============================================================

WITH customer_first_order AS (
    SELECT
        customer_key,
        DATE_TRUNC('month', MIN(order_date)) AS first_order_month
    FROM dbt_build.fact_orders
    GROUP BY customer_key
),

monthly_customer_activity AS (
    SELECT DISTINCT
        customer_key,
        DATE_TRUNC('month', order_date) AS activity_month
    FROM dbt_build.fact_orders
),

monthly_customer_summary AS (
    SELECT
        mca.activity_month,
        COUNT(DISTINCT CASE
            WHEN mca.activity_month = cfo.first_order_month
            THEN mca.customer_key
        END) AS new_customers,
        COUNT(DISTINCT CASE
            WHEN mca.activity_month > cfo.first_order_month
            THEN mca.customer_key
        END) AS returning_customers
    FROM monthly_customer_activity AS mca
    INNER JOIN customer_first_order AS cfo
        ON mca.customer_key = cfo.customer_key
    GROUP BY mca.activity_month
)

SELECT
    activity_month,
    new_customers,
    returning_customers,
    new_customers + returning_customers AS total_active_customers
FROM monthly_customer_summary
ORDER BY activity_month;
