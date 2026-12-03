
from pathlib import Path
import psycopg2
from dotenv import load_dotenv
import os

# Load the project's .env file
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

# Connect to the read-only source database
conn = psycopg2.connect(
    host=os.getenv("SOURCE_DB_HOST"),
    port=os.getenv("SOURCE_DB_PORT"),
    dbname=os.getenv("SOURCE_DB_NAME"),
    user=os.getenv("SOURCE_DB_USER"),
    password=os.getenv("SOURCE_DB_PASSWORD"),
    sslmode="require",
    connect_timeout=20
)

# Each check returns the number of affected records
checks = {
    "NULL category names":
        "SELECT COUNT(*) FROM shop.categories WHERE category_name IS NULL",

    "NULL customer emails":
        "SELECT COUNT(*) FROM shop.customers WHERE email IS NULL OR BTRIM(email) = ''",

    "NULL product names":
        "SELECT COUNT(*) FROM shop.products WHERE product_name IS NULL",

    "NULL order dates":
        "SELECT COUNT(*) FROM shop.orders WHERE order_date IS NULL",

    "NULL order item quantities":
        "SELECT COUNT(*) FROM shop.order_items WHERE quantity IS NULL",

    "NULL payment amounts":
        "SELECT COUNT(*) FROM shop.payments WHERE amount IS NULL",

    "Duplicate category IDs":
        """SELECT COUNT(*) FROM (
            SELECT category_id FROM shop.categories
            GROUP BY category_id HAVING COUNT(*) > 1
        ) AS duplicates""",

    "Duplicate customer IDs":
        """SELECT COUNT(*) FROM (
            SELECT customer_id FROM shop.customers
            GROUP BY customer_id HAVING COUNT(*) > 1
        ) AS duplicates""",

    "Duplicate product IDs":
        """SELECT COUNT(*) FROM (
            SELECT product_id FROM shop.products
            GROUP BY product_id HAVING COUNT(*) > 1
        ) AS duplicates""",

    "Duplicate order IDs":
        """SELECT COUNT(*) FROM (
            SELECT order_id FROM shop.orders
            GROUP BY order_id HAVING COUNT(*) > 1
        ) AS duplicates""",

    "Duplicate order item IDs":
        """SELECT COUNT(*) FROM (
            SELECT order_item_id FROM shop.order_items
            GROUP BY order_item_id HAVING COUNT(*) > 1
        ) AS duplicates""",

    "Duplicate payment IDs":
        """SELECT COUNT(*) FROM (
            SELECT payment_id FROM shop.payments
            GROUP BY payment_id HAVING COUNT(*) > 1
        ) AS duplicates""",

    "Addresses without customers":
        """SELECT COUNT(*) FROM shop.addresses a
        LEFT JOIN shop.customers c ON a.customer_id = c.customer_id
        WHERE c.customer_id IS NULL""",

    "Products without categories":
        """SELECT COUNT(*) FROM shop.products p
        LEFT JOIN shop.categories c ON p.category_id = c.category_id
        WHERE p.category_id IS NOT NULL AND c.category_id IS NULL""",

    "Orders without customers":
        """SELECT COUNT(*) FROM shop.orders o
        LEFT JOIN shop.customers c ON o.customer_id = c.customer_id
        WHERE c.customer_id IS NULL""",

    "Order items without orders":
        """SELECT COUNT(*) FROM shop.order_items oi
        LEFT JOIN shop.orders o ON oi.order_id = o.order_id
        WHERE o.order_id IS NULL""",

    "Order items without products":
        """SELECT COUNT(*) FROM shop.order_items oi
        LEFT JOIN shop.products p ON oi.product_id = p.product_id
        WHERE p.product_id IS NULL""",

    "Payments without orders":
        """SELECT COUNT(*) FROM shop.payments p
        LEFT JOIN shop.orders o ON p.order_id = o.order_id
        WHERE o.order_id IS NULL""",

    "Negative product prices":
        "SELECT COUNT(*) FROM shop.products WHERE unit_price < 0 OR cost_price < 0",

    "Negative order totals":
        "SELECT COUNT(*) FROM shop.orders WHERE total_amount < 0",

    "Invalid order item quantities":
        "SELECT COUNT(*) FROM shop.order_items WHERE quantity <= 0",

    "Negative payment amounts":
        "SELECT COUNT(*) FROM shop.payments WHERE amount < 0",
}

try:
    with conn.cursor() as cursor:
        print("\n===== SOURCE DATA QUALITY REPORT =====\n")

        for description, query in checks.items():
            cursor.execute(query)
            result = cursor.fetchone()[0]
            print(f"{description}: {result}")

        # Check whether orders have more than one payment
        cursor.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT order_id
                FROM shop.payments
                GROUP BY order_id
                HAVING COUNT(*) > 1
            ) AS multiple_payments
        """)
        print(
            "\nOrders with multiple payment records:",
            cursor.fetchone()[0]
        )

        # Check whether customers have more than one address
        cursor.execute("""
            SELECT COUNT(*)
            FROM (
                SELECT customer_id
                FROM shop.addresses
                GROUP BY customer_id
                HAVING COUNT(*) > 1
            ) AS multiple_addresses
        """)
        print(
            "Customers with multiple addresses:",
            cursor.fetchone()[0]
        )

    print("\nData quality checks completed successfully.")

except Exception as error:
    print("DATA QUALITY CHECK FAILED:", error)

finally:
    conn.close()
    print("Source database connection closed.")
