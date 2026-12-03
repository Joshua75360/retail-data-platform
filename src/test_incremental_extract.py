
from incremental_extract import (
    get_source_connection,
    get_source_current_time,
    extract_incremental_table
)

from logger import logger


TABLE_NAME = "order_items"


def main():
    connection = None

    try:
        logger.info("Starting incremental extraction test.")

        connection = get_source_connection()

        upper_boundary = get_source_current_time(connection)

        logger.info(
            "Source upper boundary: %s",
            upper_boundary
        )

        # Use the initialized watermark from our project.
        import psycopg2
        import os

        warehouse = psycopg2.connect(
            host=os.getenv("WAREHOUSE_DB_HOST"),
            port=int(os.getenv("WAREHOUSE_DB_PORT")),
            dbname=os.getenv("WAREHOUSE_DB_NAME"),
            user=os.getenv("WAREHOUSE_DB_USER"),
            password=os.getenv("WAREHOUSE_DB_PASSWORD")
        )

        cursor = warehouse.cursor()

        cursor.execute(
            """
            SELECT last_successful_updated_at
            FROM staging.etl_watermarks
            WHERE table_name = %s;
            """,
            (TABLE_NAME,)
        )

        result = cursor.fetchone()

        if result is None:
            raise ValueError("Watermark not found.")

        last_watermark = result[0]

        cursor.close()
        warehouse.close()

        data = extract_incremental_table(
            connection,
            TABLE_NAME,
            last_watermark,
            upper_boundary
        )

        print("\n========== INCREMENTAL EXTRACTION TEST ==========")
        print("Table:", TABLE_NAME)
        print("Last watermark:", last_watermark)
        print("Upper boundary:", upper_boundary)
        print("Records extracted:", len(data["rows"]))
        print("Extraction test completed.")

    except Exception:
        logger.exception("Incremental extraction test failed.")
        raise

    finally:
        if connection:
            connection.close()
            logger.info("Source connection closed.")


if __name__ == "__main__":
    main()
