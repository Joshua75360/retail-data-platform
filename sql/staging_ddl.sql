
-- ============================================================
-- RETAIL DATA WAREHOUSE
-- STAGING TABLES
-- Database: retail_dw
-- Schema: staging
-- Purpose: Store raw copies of source data
-- ============================================================

-- 1. CATEGORIES
CREATE TABLE IF NOT EXISTS staging.categories (
    category_id INTEGER PRIMARY KEY,
    category_name TEXT NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- 2. CUSTOMERS
CREATE TABLE IF NOT EXISTS staging.customers (
    customer_id BIGINT PRIMARY KEY,
    first_name TEXT NOT NULL,
    last_name TEXT NOT NULL,
    email TEXT,
    phone TEXT,
    signup_date DATE NOT NULL,
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- 3. ADDRESSES
CREATE TABLE IF NOT EXISTS staging.addresses (
    address_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    address_type TEXT NOT NULL,
    address_line TEXT NOT NULL,
    city TEXT NOT NULL,
    state TEXT NOT NULL,
    country TEXT NOT NULL,
    postal_code TEXT,
    is_default BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- 4. PRODUCTS
CREATE TABLE IF NOT EXISTS staging.products (
    product_id BIGINT PRIMARY KEY,
    category_id INTEGER NOT NULL,
    sku TEXT NOT NULL,
    product_name TEXT NOT NULL,
    unit_price NUMERIC(12,2) NOT NULL,
    cost_price NUMERIC(12,2),
    is_active BOOLEAN NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- 5. ORDERS
CREATE TABLE IF NOT EXISTS staging.orders (
    order_id BIGINT PRIMARY KEY,
    customer_id BIGINT NOT NULL,
    shipping_address_id BIGINT,
    order_date TIMESTAMPTZ NOT NULL,
    status TEXT NOT NULL,
    total_amount NUMERIC(12,2) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- 6. ORDER ITEMS
CREATE TABLE IF NOT EXISTS staging.order_items (
    order_item_id BIGINT PRIMARY KEY,
    order_id BIGINT NOT NULL,
    product_id BIGINT NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(12,2) NOT NULL,
    discount_pct NUMERIC(5,2) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);

-- 7. PAYMENTS
CREATE TABLE IF NOT EXISTS staging.payments (
    payment_id BIGINT PRIMARY KEY,
    order_id BIGINT NOT NULL,
    payment_method TEXT NOT NULL,
    payment_status TEXT NOT NULL,
    amount NUMERIC(12,2) NOT NULL,
    transaction_ref TEXT,
    paid_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL,
    updated_at TIMESTAMPTZ NOT NULL
);


-- ============================================================
-- 8. ETL WATERMARKS
-- Purpose: Track the last successful incremental extraction
-- ============================================================

CREATE TABLE IF NOT EXISTS staging.etl_watermarks (
    table_name TEXT PRIMARY KEY,
    last_successful_updated_at TIMESTAMPTZ NOT NULL,
    recorded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);


-- ============================================================
-- 9. PIPELINE RUN LOG
-- Purpose: Record each pipeline execution
-- ============================================================

CREATE TABLE IF NOT EXISTS staging.pipeline_run_log (
    run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    pipeline_name TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    run_status TEXT NOT NULL DEFAULT 'running',
    total_rows_read BIGINT NOT NULL DEFAULT 0,
    total_rows_loaded BIGINT NOT NULL DEFAULT 0,
    error_message TEXT,

    CONSTRAINT pipeline_run_log_status_check
        CHECK (run_status IN ('running', 'success', 'failed')),

    CONSTRAINT pipeline_run_log_rows_check
        CHECK (
            total_rows_read >= 0
            AND total_rows_loaded >= 0
        )
);


-- ============================================================
-- 10. PIPELINE TABLE RUN LOG
-- Purpose: Record extraction and loading statistics per table
-- ============================================================

CREATE TABLE IF NOT EXISTS staging.pipeline_table_run_log (
    table_run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id BIGINT NOT NULL,
    table_name TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMPTZ,
    run_status TEXT NOT NULL DEFAULT 'running',
    rows_read BIGINT NOT NULL DEFAULT 0,
    rows_loaded BIGINT NOT NULL DEFAULT 0,
    error_message TEXT,

    CONSTRAINT pipeline_table_run_log_run_fk
        FOREIGN KEY (run_id)
        REFERENCES staging.pipeline_run_log(run_id),

    CONSTRAINT pipeline_table_run_log_status_check
        CHECK (run_status IN ('running', 'success', 'failed')),

    CONSTRAINT pipeline_table_run_log_rows_check
        CHECK (
            rows_read >= 0
            AND rows_loaded >= 0
        )
);


-- ============================================================
-- INDEXES FOR PIPELINE RUN HISTORY
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_pipeline_run_log_started_at
    ON staging.pipeline_run_log (started_at DESC);

CREATE INDEX IF NOT EXISTS idx_pipeline_table_run_log_run_id
    ON staging.pipeline_table_run_log (run_id);