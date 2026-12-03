
import os
import psycopg2
from dotenv import load_dotenv
from pathlib import Path

from logger import logger


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE)

SOURCE_TABLES = [
    "categories",
    "customers",
    "addresses",
    "products",
    "orders",
    "order_items",
    "payments"
]

BATCH_SIZE = 500


def get_source_connection():
    """Connect to the source database in read-only mode."""

    connection = psycopg2.connect(
        host=os.getenv("SOURCE_DB_HOST"),
        port=int(os.getenv("SOURCE_DB_PORT")),
        dbname=os.getenv("SOURCE_DB_NAME"),
        user=os.getenv("SOURCE_DB_USER"),
        password=os.getenv("SOURCE_DB_PASSWORD"),
        sslmode="require",
        connect_timeout=15
    )

    connection.set_session(readonly=True)

    return connection


def extract_all_tables(table_names=None):
    """
    Extract selected source tables.

    If no table list is provided, extract all seven tables.
    Records are fetched in batches of 500.
    """

    if table_names is None:
        table_names = SOURCE_TABLES

    # Validate requested tables against the approved list.
    for table_name in table_names:
        if table_name not in SOURCE_TABLES:
            raise ValueError(
                f"Table not allowed for extraction: {table_name}"
            )

    if len(table_names) != len(set(table_names)):
        raise ValueError("Duplicate table names were supplied.")

    extracted_data = {}
    connection = None

    try:
        connection = get_source_connection()

        logger.info("Source database connection successful.")
        logger.info(
            "Starting extraction of %s table(s).",
            len(table_names)
        )

        for table_name in table_names:

            logger.info("Extracting table: %s", table_name)

            cursor = connection.cursor()

            try:
                # Table names are validated against SOURCE_TABLES.
                query = f"SELECT * FROM shop.{table_name};"
                cursor.execute(query)

                columns = [
                    description[0]
                    for description in cursor.description
                ]

                rows = []

                while True:
                    batch = cursor.fetchmany(BATCH_SIZE)

                    if not batch:
                        break

                    rows.extend(batch)

                extracted_data[table_name] = {
                    "columns": columns,
                    "rows": rows
                }

                logger.info(
                    "%s: %s records extracted.",
                    table_name,
                    len(rows)
                )

            finally:
                cursor.close()

        logger.info("Extraction completed successfully.")

        return extracted_data

    except Exception as error:
        logger.exception("Extraction failed: %s", error)
        raise

    finally:
        if connection:
            connection.close()
            logger.info("Source database connection closed.")
