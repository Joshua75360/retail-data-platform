import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parent))

from incremental_extract import (
    get_source_connection,
    extract_incremental_chunks,
    BATCH_SIZE
)

# Broad UTC date range covering the source data.
start = datetime(2025, 1, 1, tzinfo=timezone.utc)
end = datetime(2027, 1, 1, tzinfo=timezone.utc)

connection = None

try:
    connection = get_source_connection()

    chunks = list(
        extract_incremental_chunks(
            connection,
            "order_items",
            start,
            end
        )
    )

    chunk_sizes = [len(chunk["rows"]) for chunk in chunks]

    all_rows = [
        row
        for chunk in chunks
        for row in chunk["rows"]
    ]

    primary_key_index = chunks[0]["columns"].index("order_item_id") if chunks else None

    unique_ids = (
        {row[primary_key_index] for row in all_rows}
        if chunks else set()
    )

    total_records = len(all_rows)

    print("\nORDER ITEMS PAGINATION TEST")
    print("-" * 45)
    print(f"Total records extracted: {total_records}")
    print(f"Number of chunks: {len(chunks)}")
    print(f"Chunk sizes: {chunk_sizes}")
    print(f"Largest chunk: {max(chunk_sizes, default=0)}")
    print(f"Unique order item IDs: {len(unique_ids)}")
    print("-" * 45)

    print(
        "PASS: No chunk exceeded 500 records."
        if all(size <= BATCH_SIZE for size in chunk_sizes)
        else "FAIL: A chunk exceeded 500 records."
    )

    print(
        "PASS: No duplicate order item IDs."
        if total_records == len(unique_ids)
        else "FAIL: Duplicate order item IDs detected."
    )

finally:
    if connection:
        connection.close()
        print("\nSource connection closed.")
