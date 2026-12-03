
from logger import logger

from extract import extract_all_tables
from load import load_all_tables
from incremental_pipeline import run_incremental_pipeline


REFERENCE_TABLES = [
    "categories",
    "products"
]


def main():

    logger.info("========== RETAIL DATA PIPELINE STARTED ==========")

    try:

        # STEP 1: Fully extract reference tables.
        logger.info("STEP 1: Starting reference table extraction.")

        reference_data = extract_all_tables(
            REFERENCE_TABLES
        )

        # STEP 2: Load reference tables into staging.
        logger.info("STEP 2: Loading reference tables.")

        load_all_tables(reference_data)

        # STEP 3: Run incremental pipeline for remaining tables.
        logger.info("STEP 3: Starting incremental pipeline.")

        run_incremental_pipeline()

        logger.info("========== RETAIL DATA PIPELINE COMPLETED ==========")

    except Exception:

        logger.exception("RETAIL DATA PIPELINE FAILED.")

        raise


if __name__ == "__main__":
    main()
