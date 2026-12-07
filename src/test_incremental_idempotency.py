import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parent))

from incremental_extract import (
    get_source_connection,
    extract_incremental_chunks
)

from incremental_pipeline import (
    get_warehouse_connection,
    load_incremental_table
)

TABLE = "order_items"

START = datetime(2026, 11, 22, 0, 0, 0, tzinfo=timezone.utc)
END = datetime(2026, 11, 24, 0, 0, 0, tzinfo=timezone.utc)


def get_counts(warehouse):
    cursor = warehouse.cursor()

    try:
        cursor.execute("""
            SELECT
                COUNT(*),
                COUNT(DISTINCT order_item_id)
            FROM staging.order_items
            WHERE updated_at >= %s
              AND updated_at < %s;
        """, (START, END))

        return cursor.fetchone()

    finally:
        cursor.close()


source = None
warehouse = None

try:
    source = get_source_connection()
    warehouse = get_warehouse_connection()

    chunks = list(
        extract_incremental_chunks(
            source,
            TABLE,
            START,
            END
        )
    )

    total_extracted = sum(
        len(chunk["rows"]) for chunk in chunks
    )

    print("Extracted source records:", total_extracted)

    before = get_counts(warehouse)
    print("Before loading - total, distinct:", before)

    first_load = sum(
        load_incremental_table(warehouse, TABLE, chunk)
        for chunk in chunks
    )

    after_first = get_counts(warehouse)
    print("First load - rows processed:", first_load)
    print("After first load - total, distinct:", after_first)

    second_load = sum(
        load_incremental_table(warehouse, TABLE, chunk)
        for chunk in chunks
    )

    after_second = get_counts(warehouse)
    print("Second load - rows processed:", second_load)
    print("After second load - total, distinct:", after_second)

    print("\nIDEMPOTENCY TEST")
    print("First load preserved row count:", after_first == before)
    print("Second load preserved row count:", after_second == before)

    warehouse.rollback()
    print("Test transaction rolled back.")

finally:
    if source:
        source.close()

    if warehouse:
        warehouse.close()

    print("Database connections closed.")
