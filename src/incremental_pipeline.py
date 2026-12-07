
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

PIPELINE_NAME = "retail_incremental_pipeline"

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


def create_pipeline_run(warehouse):
    """Create a new pipeline execution record."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO staging.pipeline_run_log (
                pipeline_name,
                run_status
            )
            VALUES (%s, 'running')
            RETURNING run_id;
            """,
            (PIPELINE_NAME,)
        )

        run_id = cursor.fetchone()[0]
        warehouse.commit()

        logger.info(
            "Pipeline run started. Run ID: %s",
            run_id
        )

        return run_id

    finally:
        cursor.close()


def create_table_run(warehouse, run_id, table_name):
    """Create a processing record for an individual table."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO staging.pipeline_table_run_log (
                run_id,
                table_name,
                run_status
            )
            VALUES (%s, %s, 'running')
            RETURNING table_run_id;
            """,
            (run_id, table_name)
        )

        table_run_id = cursor.fetchone()[0]
        warehouse.commit()

        return table_run_id

    finally:
        cursor.close()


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


def update_table_run_counts(
    warehouse,
    table_run_id,
    rows_read,
    rows_loaded
):
    """Record counts for a successfully committed chunk."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            UPDATE staging.pipeline_table_run_log
            SET
                rows_read = rows_read + %s,
                rows_loaded = rows_loaded + %s
            WHERE table_run_id = %s;
            """,
            (rows_read, rows_loaded, table_run_id)
        )

        if cursor.rowcount != 1:
            raise ValueError(
                f"Could not update table run {table_run_id}"
            )

    finally:
        cursor.close()


def finish_table_run(
    warehouse,
    table_run_id,
    status,
    error_message=None
):
    """Mark an individual table execution as completed."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            UPDATE staging.pipeline_table_run_log
            SET
                run_status = %s,
                completed_at = CURRENT_TIMESTAMP,
                error_message = %s
            WHERE table_run_id = %s;
            """,
            (
                status,
                error_message,
                table_run_id
            )
        )

        if cursor.rowcount != 1:
            raise ValueError(
                f"Could not finish table run {table_run_id}"
            )

    finally:
        cursor.close()


def finish_pipeline_run(
    warehouse,
    run_id,
    status,
    total_rows_read,
    total_rows_loaded,
    error_message=None
):
    """Mark the complete pipeline execution as successful or failed."""

    cursor = warehouse.cursor()

    try:
        cursor.execute(
            """
            UPDATE staging.pipeline_run_log
            SET
                completed_at = CURRENT_TIMESTAMP,
                run_status = %s,
                total_rows_read = %s,
                total_rows_loaded = %s,
                error_message = %s
            WHERE run_id = %s;
            """,
            (
                status,
                total_rows_read,
                total_rows_loaded,
                error_message,
                run_id
            )
        )

        if cursor.rowcount != 1:
            raise ValueError(
                f"Could not finish pipeline run {run_id}"
            )

    finally:
        cursor.close()


def run_incremental_pipeline():

    source = None
    warehouse = None
    run_id = None

    total_rows_read = 0
    total_rows_loaded = 0

    try:

        logger.info(
            "========== INCREMENTAL PIPELINE STARTED =========="
        )

        # Connect to the warehouse first so the run can be logged
        # even if the source connection subsequently fails.
        warehouse = connect_with_retry(
            get_warehouse_connection,
            "Warehouse database"
        )

        # Create a durable pipeline run record.
        run_id = create_pipeline_run(warehouse)

        # Connect to the source database.
        source = connect_with_retry(
            get_source_connection,
            "Source database"
        )

        # Capture one consistent source-time boundary.
        upper_boundary = get_source_current_time(source)

        logger.info(
            "Pipeline run %s. Source upper boundary: %s",
            run_id,
            upper_boundary
        )

        for table_name in INCREMENTAL_TABLES:

            logger.info(
                "Processing table: %s",
                table_name
            )

            table_run_id = create_table_run(
                warehouse,
                run_id,
                table_name
            )

            table_read = 0
            table_loaded = 0

            try:

                last_watermark = get_watermark(
                    warehouse,
                    table_name
                )

                # Extract and load one chunk at a time.
                for table_data in extract_incremental_chunks(
                    source,
                    table_name,
                    last_watermark,
                    upper_boundary
                ):

                    rows_read = len(table_data["rows"])

                    loaded_count = load_incremental_table(
                        warehouse,
                        table_name,
                        table_data
                    )

                    # Log counts in the same transaction as the
                    # corresponding staging-table load.
                    update_table_run_counts(
                        warehouse,
                        table_run_id,
                        rows_read,
                        loaded_count
                    )

                    warehouse.commit()

                    table_read += rows_read
                    table_loaded += loaded_count

                    total_rows_read += rows_read
                    total_rows_loaded += loaded_count

                    logger.info(
                        "%s: %s rows read and %s rows loaded.",
                        table_name,
                        rows_read,
                        loaded_count
                    )

                # Advance watermark and finish table log together.
                update_watermark(
                    warehouse,
                    table_name,
                    upper_boundary
                )

                finish_table_run(
                    warehouse,
                    table_run_id,
                    "success"
                )

                warehouse.commit()

                logger.info(
                    "%s completed. Rows read: %s. Rows loaded: %s.",
                    table_name,
                    table_read,
                    table_loaded
                )

            except Exception as table_error:

                warehouse.rollback()

                # Preserve the original error if logging also fails.
                try:
                    finish_table_run(
                        warehouse,
                        table_run_id,
                        "failed",
                        str(table_error)[:4000]
                    )

                    warehouse.commit()

                except Exception:
                    warehouse.rollback()

                    logger.exception(
                        "Could not record failure for table %s.",
                        table_name
                    )

                raise

        # All five tables completed successfully.
        finish_pipeline_run(
            warehouse,
            run_id,
            "success",
            total_rows_read,
            total_rows_loaded
        )

        warehouse.commit()

        logger.info(
            "Pipeline run %s completed successfully. "
            "Total rows read: %s. Total rows loaded: %s.",
            run_id,
            total_rows_read,
            total_rows_loaded
        )

        logger.info(
            "========== INCREMENTAL PIPELINE FINISHED =========="
        )

    except Exception as pipeline_error:

        if warehouse and run_id is not None:

            warehouse.rollback()

            try:
                finish_pipeline_run(
                    warehouse,
                    run_id,
                    "failed",
                    total_rows_read,
                    total_rows_loaded,
                    str(pipeline_error)[:4000]
                )

                warehouse.commit()

            except Exception:
                warehouse.rollback()

                logger.exception(
                    "Could not record pipeline failure."
                )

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
