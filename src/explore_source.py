
import os
from pathlib import Path

import psycopg2
from psycopg2 import sql
from dotenv import load_dotenv

# Find and load the main project .env file
PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")

# These are the seven tables required by the guide
TABLES = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments"
]


def explore_source():

    connection = None

    try:
        print("\nConnecting to instructor's database...")

        connection = psycopg2.connect(
            host=os.getenv("SOURCE_DB_HOST"),
            port=int(os.getenv("SOURCE_DB_PORT")),
            dbname=os.getenv("SOURCE_DB_NAME"),
            user=os.getenv("SOURCE_DB_USER"),
            password=os.getenv("SOURCE_DB_PASSWORD"),
            sslmode="require",
            connect_timeout=20
        )

        print("SUCCESS! Source database connected.\n")

        cursor = connection.cursor()

        # Check which required tables exist
        cursor.execute("""
            SELECT table_name
            FROM information_schema.tables
            WHERE table_schema = 'shop'
              AND table_type = 'BASE TABLE'
            ORDER BY table_name;
        """)

        available_tables = {
            row[0] for row in cursor.fetchall()
        }

        print("SOURCE TABLE INVENTORY")
        print("=" * 50)

        for table in TABLES:

            if table not in available_tables:
                print(f"{table}: NOT FOUND")
                continue

            # Count records in each table
            query = sql.SQL(
                "SELECT COUNT(*) FROM {}.{}"
            ).format(
                sql.Identifier("shop"),
                sql.Identifier(table)
            )

            cursor.execute(query)
            total_rows = cursor.fetchone()[0]

            print(f"{table}: {total_rows:,} records")

        print("\nTABLE COLUMN DETAILS")
        print("=" * 50)

        for table in TABLES:

            if table not in available_tables:
                continue

            cursor.execute("""
                SELECT column_name, data_type, is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'shop'
                  AND table_name = %s
                ORDER BY ordinal_position;
            """, (table,))

            columns = cursor.fetchall()

            print(f"\nTABLE: {table}")

            for column in columns:
                print(
                    f"  {column[0]} | "
                    f"{column[1]} | "
                    f"Nullable: {column[2]}"
                )

        cursor.close()

        print("\nSOURCE DATABASE EXPLORATION COMPLETED.")

    except Exception as error:
        print("\nEXPLORATION FAILED:", error)

    finally:
        if connection:
            connection.close()
            print("\nDatabase connection closed.")


if __name__ == "__main__":
    explore_source()
