
import os
import psycopg2
from dotenv import load_dotenv
from pathlib import Path

from logger import logger


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)


BATCH_SIZE = 500

INCREMENTAL_TABLES = [
    "customers",
    "addresses",
    "orders",
    "order_items",
    "payments"
]

PRIMARY_KEYS = {
    "customers": "customer_id",
    "addresses": "address_id",
    "orders": "order_id",
    "order_items": "order_item_id",
    "payments": "payment_id"
}


def get_source_connection():
    """Connect to source database in read-only mode."""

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


def get_source_current_time(connection):
    """Get the current timestamp from the source database."""

    cursor = connection.cursor()

    try:
        cursor.execute("SELECT CURRENT_TIMESTAMP;")

        return cursor.fetchone()[0]

    finally:
        cursor.close()


def extract_incremental_chunks(
    connection,
    table_name,
    last_watermark,
    upper_boundary
):
    """
    Extract records using keyset pagination.

    Each database query returns at most 500 records.
    """

    if table_name not in INCREMENTAL_TABLES:
        raise ValueError(
            f"Table not allowed: {table_name}"
        )

    primary_key = PRIMARY_KEYS[table_name]

    last_updated_at = last_watermark
    last_primary_key = None

    total_extracted = 0

    logger.info(
        "Starting chunk extraction: %s",
        table_name
    )

    while True:

        cursor = connection.cursor()

        try:

            if last_primary_key is None:

                query = f"""
                    SELECT *
                    FROM shop.{table_name}
                    WHERE updated_at >= %s
                      AND updated_at <= %s
                    ORDER BY updated_at, {primary_key}
                    LIMIT %s;
                """

                cursor.execute(
                    query,
                    (
                        last_watermark,
                        upper_boundary,
                        BATCH_SIZE
                    )
                )

            else:

                query = f"""
                    SELECT *
                    FROM shop.{table_name}
                    WHERE updated_at <= %s
                      AND (
                          updated_at > %s
                          OR (
                              updated_at = %s
                              AND {primary_key} > %s
                          )
                      )
                    ORDER BY updated_at, {primary_key}
                    LIMIT %s;
                """

                cursor.execute(
                    query,
                    (
                        upper_boundary,
                        last_updated_at,
                        last_updated_at,
                        last_primary_key,
                        BATCH_SIZE
                    )
                )

            columns = [
                description[0]
                for description in cursor.description
            ]

            rows = cursor.fetchall()

        finally:
            cursor.close()

        if not rows:
            break

        total_extracted += len(rows)

        last_row = rows[-1]

        column_positions = {
            column: index
            for index, column in enumerate(columns)
        }

        last_updated_at = last_row[
            column_positions["updated_at"]
        ]

        last_primary_key = last_row[
            column_positions[primary_key]
        ]

        logger.info(
            "%s: extracted chunk of %s records.",
            table_name,
            len(rows)
        )

        yield {
            "columns": columns,
            "rows": rows
        }

    logger.info(
        "%s: total records extracted: %s",
        table_name,
        total_extracted
    )
