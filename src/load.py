


import os
import psycopg2
from psycopg2 import sql
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from pathlib import Path

from logger import logger

# Locate project folder and load environment variables
PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"
load_dotenv(dotenv_path=ENV_FILE)

BATCH_SIZE = 500

# Primary keys for each staging table
PRIMARY_KEYS = {
    "categories": "category_id",
    "customers": "customer_id",
    "addresses": "address_id",
    "products": "product_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id"
}


def get_warehouse_connection():
    """Connect to the local retail_dw database."""

    return psycopg2.connect(
        host=os.getenv("WAREHOUSE_DB_HOST"),
        port=int(os.getenv("WAREHOUSE_DB_PORT")),
        dbname=os.getenv("WAREHOUSE_DB_NAME"),
        user=os.getenv("WAREHOUSE_DB_USER"),
        password=os.getenv("WAREHOUSE_DB_PASSWORD"),
        connect_timeout=15
    )


def load_all_tables(extracted_data):
    """
    Load extracted records into local staging tables.
    Existing records are updated instead of duplicated.
    """

    connection = None

    try:
        connection = get_warehouse_connection()
        cursor = connection.cursor()

        logger.info("Warehouse connection successful.")
        logger.info("Starting staging data load.")

        for table_name, table_data in extracted_data.items():

            if table_name not in PRIMARY_KEYS:
                raise ValueError(
                    f"Unexpected table: {table_name}"
                )

            columns = table_data["columns"]
            rows = table_data["rows"]
            primary_key = PRIMARY_KEYS[table_name]

            if primary_key not in columns:
                raise ValueError(
                    f"Primary key missing from {table_name}"
                )

            if not rows:
                logger.info("%s has no records to load.", table_name)
                continue

            # Prepare columns safely
            column_names = sql.SQL(", ").join(
                sql.Identifier(column)
                for column in columns
            )

            # Update every column except the primary key
            update_columns = [
                column for column in columns
                if column != primary_key
            ]

            update_statement = sql.SQL(", ").join(
                sql.SQL("{} = EXCLUDED.{}").format(
                    sql.Identifier(column),
                    sql.Identifier(column)
                )
                for column in update_columns
            )

            # Build the UPSERT statement
            query = sql.SQL("""
                INSERT INTO {}.{} ({})
                VALUES %s
                ON CONFLICT ({})
                DO UPDATE SET {}
            """).format(
                sql.Identifier("staging"),
                sql.Identifier(table_name),
                column_names,
                sql.Identifier(primary_key),
                update_statement
            )

            # Insert records in batches
            execute_values(
                cursor,
                query.as_string(connection),
                rows,
                page_size=BATCH_SIZE
            )

            logger.info(
                "%s: %s records inserted or updated.",
                table_name,
                len(rows)
            )

        # Save all seven tables together
        connection.commit()

        logger.info("All staging tables loaded successfully.")

    except Exception as error:

        if connection:
            connection.rollback()

        logger.exception("Staging load failed: %s", error)

        raise

    finally:

        if connection:
            connection.close()
            logger.info("Warehouse connection closed.")
