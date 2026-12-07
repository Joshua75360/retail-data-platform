from incremental_extract import (
    get_source_connection,
    get_source_current_time,
    extract_incremental_chunks
)

from incremental_pipeline import (
    get_warehouse_connection,
    get_watermark
)

from logger import logger


TABLE_NAME = "order_items"


def main():
    source = None
    warehouse = None

    try:
        logger.info("Starting incremental extraction test.")

        source = get_source_connection()
        warehouse = get_warehouse_connection()

        upper_boundary = get_source_current_time(source)
        last_watermark = get_watermark(warehouse, TABLE_NAME)

        logger.info("Table: %s", TABLE_NAME)
        logger.info("Last watermark: %s", last_watermark)
        logger.info("Upper boundary: %s", upper_boundary)

        total_records = 0
        total_chunks = 0

        for chunk in extract_incremental_chunks(
            source,
            TABLE_NAME,
            last_watermark,
            upper_boundary
        ):
            chunk_count = len(chunk["rows"])

            total_records += chunk_count
            total_chunks += 1

            logger.info(
                "Chunk %s extracted: %s records.",
                total_chunks,
                chunk_count
            )

        print("\n========== INCREMENTAL EXTRACTION TEST ==========")
        print("Table:", TABLE_NAME)
        print("Last watermark:", last_watermark)
        print("Upper boundary:", upper_boundary)
        print("Total chunks:", total_chunks)
        print("Total records extracted:", total_records)
        print("Incremental extraction test completed.")

    except Exception:
        logger.exception("Incremental extraction test failed.")
        raise

    finally:
        if source:
            source.close()
            logger.info("Source connection closed.")

        if warehouse:
            warehouse.close()
            logger.info("Warehouse connection closed.")


if __name__ == "__main__":
    main()