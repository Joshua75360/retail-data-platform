
-- =====================================================
-- RETAIL DATA WAREHOUSE
-- STEP 1: CREATE DIMENSION TABLES
-- Database: retail_dw
-- Schema: analytics
-- =====================================================

-- 1. CUSTOMER DIMENSION
CREATE TABLE IF NOT EXISTS analytics.dim_customer (
    customer_key SERIAL PRIMARY KEY,
    customer_id INTEGER UNIQUE NOT NULL,
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    email VARCHAR(255),
    phone VARCHAR(30),
    signup_date DATE,
    is_active BOOLEAN
);

-- 2. PRODUCT DIMENSION
CREATE TABLE IF NOT EXISTS analytics.dim_product (
    product_key SERIAL PRIMARY KEY,
    product_id INTEGER UNIQUE NOT NULL,
    category_id INTEGER,
    category_name VARCHAR(150),
    product_name VARCHAR(255) NOT NULL,
    sku VARCHAR(100),
    unit_price NUMERIC(12,2),
    cost_price NUMERIC(12,2),
    is_active BOOLEAN
);

-- 3. DATE DIMENSION
CREATE TABLE IF NOT EXISTS analytics.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE UNIQUE NOT NULL,
    day INTEGER,
    month INTEGER,
    month_name VARCHAR(20),
    quarter INTEGER,
    year INTEGER
);

-- 4. PAYMENT METHOD DIMENSION
CREATE TABLE IF NOT EXISTS analytics.dim_payment_method (
    payment_method_key SERIAL PRIMARY KEY,
    payment_method VARCHAR(100) UNIQUE NOT NULL
);







-- =====================================================
-- STEP 2: CREATE FACT TABLES
-- =====================================================

-- 5. ORDER ITEMS FACT TABLE
CREATE TABLE IF NOT EXISTS analytics.fact_order_items (
    order_item_id BIGINT PRIMARY KEY,
    order_id INTEGER NOT NULL,

    customer_key INTEGER NOT NULL,
    product_key INTEGER NOT NULL,
    date_key INTEGER NOT NULL,

    quantity INTEGER NOT NULL,
    unit_price NUMERIC(12,2) NOT NULL,
    discount_pct NUMERIC(5,2),
    sales_amount NUMERIC(14,2),

    CONSTRAINT fk_order_customer
        FOREIGN KEY (customer_key)
        REFERENCES analytics.dim_customer(customer_key),

    CONSTRAINT fk_order_product
        FOREIGN KEY (product_key)
        REFERENCES analytics.dim_product(product_key),

    CONSTRAINT fk_order_date
        FOREIGN KEY (date_key)
        REFERENCES analytics.dim_date(date_key)
);


-- 6. PAYMENTS FACT TABLE
CREATE TABLE IF NOT EXISTS analytics.fact_payments (
    payment_id BIGINT PRIMARY KEY,
    order_id INTEGER NOT NULL,

    customer_key INTEGER NOT NULL,
    date_key INTEGER,
    payment_method_key INTEGER NOT NULL,

    payment_status VARCHAR(50),
    amount NUMERIC(14,2) NOT NULL,

    CONSTRAINT fk_payment_customer
        FOREIGN KEY (customer_key)
        REFERENCES analytics.dim_customer(customer_key),

    CONSTRAINT fk_payment_date
        FOREIGN KEY (date_key)
        REFERENCES analytics.dim_date(date_key),

    CONSTRAINT fk_payment_method
        FOREIGN KEY (payment_method_key)
        REFERENCES analytics.dim_payment_method(payment_method_key)
);
