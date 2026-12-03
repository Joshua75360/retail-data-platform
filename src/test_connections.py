
import os
import psycopg2
from dotenv import load_dotenv
from pathlib import Path

# Find the main project folder
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load the .env file
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)

def test_warehouse_connection():
    print("\nTesting local warehouse connection...")

    connection = None

    try:
        connection = psycopg2.connect(
            host=os.getenv("WAREHOUSE_DB_HOST"),
            port=os.getenv("WAREHOUSE_DB_PORT"),
            dbname=os.getenv("WAREHOUSE_DB_NAME"),
            user=os.getenv("WAREHOUSE_DB_USER"),
            password=os.getenv("WAREHOUSE_DB_PASSWORD")
        )

        cursor = connection.cursor()

        cursor.execute("SELECT current_database();")
        result = cursor.fetchone()

        print("SUCCESS! Connected to:", result[0])

        cursor.close()

    except Exception as error:
        print("WAREHOUSE CONNECTION FAILED:", error)

    finally:
        if connection:
            connection.close()


def test_source_connection():
    print("\nTesting instructor's source database...")

    port = os.getenv("SOURCE_DB_PORT")
    username = os.getenv("SOURCE_DB_USER")
    password = os.getenv("SOURCE_DB_PASSWORD")

    if not port or not port.isdigit():
        print("WAITING: Confirm the source database port.")
        return

    if not username or not password:
        print("WAITING: Confirm source database credentials.")
        return

    connection = None

    try:
        connection = psycopg2.connect(
            host=os.getenv("SOURCE_DB_HOST"),
            port=int(port),
            dbname=os.getenv("SOURCE_DB_NAME"),
            user=username,
            password=password,
            sslmode="require",
            connect_timeout=15
        )

        cursor = connection.cursor()

        cursor.execute(
            "SELECT COUNT(*) FROM shop.customers;"
        )

        result = cursor.fetchone()

        print("SUCCESS! Source database connected.")
        print("Total customers:", result[0])

        cursor.close()

    except Exception as error:
        print("SOURCE CONNECTION FAILED:", error)

    finally:
        if connection:
            connection.close()


if __name__ == "__main__":
    test_warehouse_connection()
    test_source_connection()
