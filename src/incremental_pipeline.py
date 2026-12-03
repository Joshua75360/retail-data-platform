
import os
import time
import psycopg2

from psycopg2 import sql
from psycopg2.extras import execute_values
from dotenv import load_dotenv
from pathlib import Path

from logger import logger

from incremental_extract import (
    get_source_connection,
    get_source_current_time,
    extract_incremental_chunks
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_FILE = PROJECT_ROOT / ".env"

load_dotenv(dotenv_path=ENV_FILE, override=True)


BATCH_SIZE = 500
MAX_RETRIES = 3
RETRY_WAIT_SECONDS = 5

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


def connect_with_retry(connection_function, database_name):
    """Retry a database connection up to three times."""

    for attempt in range(1, MAX_RETRIES + 1):

        try:
            connection = connection_function()

            logger.info(
                "%s connection successful on attempt %s.",
                database_name,
                attempt
            )

            return connection

        except psycopg2.Error:

            logger.exception(
                "%s connection attempt %s of %s failed.",
                database_name,
                attempt,
                MAX_RETRIES
            )

            if attempt == MAX_RETRIES:
                logger.error(
                    "%s connection failed after %s attempts.",
                    database_name,
                    MAX_RETRIES
                )
                raise

            logger.warning(
                "Retrying %s connection in %s seconds.",
                database_name,
                RETRY_WAIT_SECONDS
            )

            time.sleep(RETRY_WAIT_SECONDS)


def get_warehouse_connection():
    """Connect to the local data warehouse."""

    return psycopg2.connect(
        host=os.getenv("WAREHOUSE_DB_HOST"),
        port=int(os.getenv("WAREHOUSE_DB_PORT")),
        dbname=os.getenv("WAREHOUSE_DB_NAME"),
        user=os.getenv("WAREHOUSE_DB_USER"),
        password=os.getenv("WAREHOUSE_DB_PASSWORD"),
        connect_timeout=15
    )


def get_watermark(warehouse, table_name):
    """Read the last successful timestamp for a table."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            SELECT last_successful_updated_at
            FROM staging.etl_watermarks
            WHERE table_name = %s;
            """,
            (table_name,)
        )

        result = cursor.fetchone()

        if result is None:
            raise ValueError(
                f"No watermark found for {table_name}"
            )

        return result[0]

    finally:
        cursor.close()


def load_incremental_table(
    warehouse,
    table_name,
    table_data
):
    """Insert or update one extracted chunk in staging."""

    columns = table_data["columns"]
    rows = table_data["rows"]

    if not rows:
        return 0

    if table_name not in PRIMARY_KEYS:
        raise ValueError(
            f"Unexpected table: {table_name}"
        )

    primary_key = PRIMARY_KEYS[table_name]

    column_names = sql.SQL(", ").join(
        sql.Identifier(column)
        for column in columns
    )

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

    cursor = warehouse.cursor()

    try:
        execute_values(
            cursor,
            query.as_string(warehouse),
            rows,
            page_size=BATCH_SIZE
        )

        return len(rows)

    finally:
        cursor.close()


def update_watermark(
    warehouse,
    table_name,
    upper_boundary
):
    """Advance watermark after successful loading."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            UPDATE staging.etl_watermarks
            SET
                last_successful_updated_at = %s,
                recorded_at = CURRENT_TIMESTAMP
            WHERE table_name = %s;
            """,
            (upper_boundary, table_name)
        )

        if cursor.rowcount != 1:
            raise ValueError(
                f"Could not update watermark for {table_name}"
            )

    finally:
        cursor.close()


def run_incremental_pipeline():

    source = None
    warehouse = None

    try:

        logger.info(
            "========== INCREMENTAL PIPELINE STARTED =========="
        )

        # Connect using the retry mechanism.
        source = connect_with_retry(
            get_source_connection,
            "Source database"
        )

        warehouse = connect_with_retry(
            get_warehouse_connection,
            "Warehouse database"
        )

        # Capture one consistent source-time boundary.
        upper_boundary = get_source_current_time(source)

        logger.info(
            "Source upper boundary: %s",
            upper_boundary
        )

        total_loaded = 0

        for table_name in INCREMENTAL_TABLES:

            logger.info(
                "Processing table: %s",
                table_name
            )

            last_watermark = get_watermark(
                warehouse,
                table_name
            )

            table_loaded = 0

            try:

                # Extract and load one chunk at a time.
                for table_data in extract_incremental_chunks(
                    source,
                    table_name,
                    last_watermark,
                    upper_boundary
                ):

                    loaded_count = load_incremental_table(
                        warehouse,
                        table_name,
                        table_data
                    )

                    warehouse.commit()

                    table_loaded += loaded_count

                    logger.info(
                        "%s: %s records loaded in this chunk.",
                        table_name,
                        loaded_count
                    )

                # Advance watermark after all chunks succeed.
                update_watermark(
                    warehouse,
                    table_name,
                    upper_boundary
                )

                warehouse.commit()

                total_loaded += table_loaded

                logger.info(
                    "%s: %s total records loaded; "
                    "watermark updated successfully.",
                    table_name,
                    table_loaded
                )

            except Exception:

                warehouse.rollback()

                logger.exception(
                    "Loading failed for %s.",
                    table_name
                )

                raise

        logger.info(
            "Incremental pipeline completed successfully. "
            "Total records loaded: %s",
            total_loaded
        )

        logger.info(
            "========== INCREMENTAL PIPELINE FINISHED =========="
        )

    except Exception:

        logger.exception(
            "Incremental pipeline failed."
        )

        raise

    finally:

        if source:
            source.close()
            logger.info("Source connection closed.")

        if warehouse:
            warehouse.close()
            logger.info("Warehouse connection closed.")


if __name__ == "__main__":
    run_incremental_pipeline()

