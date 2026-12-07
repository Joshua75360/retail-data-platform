import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parent))

from incremental_extract import (
    get_source_connection,
    extract_incremental_chunks
)

start = datetime(2026, 11, 22, 0, 0, 0, tzinfo=timezone.utc)
end = datetime(2026, 11, 24, 0, 0, 0, tzinfo=timezone.utc)

tables = [
    "customers",
    "addresses",
    "orders",
    "order_items",
    "payments"
]

connection = None

try:
    connection = get_source_connection()

    print("\nTABLE EXTRACTION RESULTS")
    print("-" * 45)

    grand_total = 0

    for table in tables:
        chunks = list(
            extract_incremental_chunks(
                connection,
                table,
                start,
                end
            )
        )

        records = sum(len(chunk["rows"]) for chunk in chunks)
        grand_total += records

        print(
            f"{table}: {records} records "
            f"in {len(chunks)} chunks"
        )

    print("-" * 45)
    print(f"TOTAL: {grand_total} records")

finally:
    if connection:
        connection.close()
        print("Source connection closed.")
