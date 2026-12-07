
import psycopg2
from psycopg2.extras import execute_values

from incremental_pipeline import get_warehouse_connection


TABLE = "recovery_test.order_items"
WATERMARK_TABLE = "recovery_test.watermark"

FIRST_CHUNK = [
    (1001, "First record"),
    (1002, "Second record"),
]

SECOND_CHUNK = [
    (1003, "Third record"),
    (1004, "Fourth record"),
]

NEW_WATERMARK = "2026-11-24 00:00:00+00"


def load_chunk(connection, rows):
    """UPSERT one chunk into the isolated test table."""

    cursor = connection.cursor()

    try:
        execute_values(
            cursor,
            f"""
            INSERT INTO {TABLE} (order_item_id, test_value)
            VALUES %s
            ON CONFLICT (order_item_id)
            DO UPDATE SET test_value = EXCLUDED.test_value;
            """,
            rows
        )

        return len(rows)

    finally:
        cursor.close()


def get_test_results(connection):
    cursor = connection.cursor()

    try:
        cursor.execute(f"""
            SELECT
                COUNT(*),
                COUNT(DISTINCT order_item_id)
            FROM {TABLE};
        """)

        counts = cursor.fetchone()

        cursor.execute(f"""
            SELECT last_successful_updated_at
            FROM {WATERMARK_TABLE}
            WHERE table_name = 'order_items';
        """)

        watermark = cursor.fetchone()[0]

        return counts, watermark

    finally:
        cursor.close()


warehouse = None

try:
    warehouse = get_warehouse_connection()

    # Start with a clean isolated test table.
    cursor = warehouse.cursor()

    cursor.execute(f"DELETE FROM {TABLE};")

    cursor.execute(f"""
        UPDATE {WATERMARK_TABLE}
        SET last_successful_updated_at =
            '2026-11-22 00:00:00+00'
        WHERE table_name = 'order_items';
    """)

    warehouse.commit()
    cursor.close()

    print("\nTEST 1: Commit first chunk")

    load_chunk(warehouse, FIRST_CHUNK)
    warehouse.commit()

    counts, watermark = get_test_results(warehouse)

    print("After first chunk:", counts)
    print("Watermark:", watermark)

    assert counts == (2, 2)

    print("\nTEST 2: Simulate failure before second chunk")

    try:
        raise RuntimeError("Simulated failure after first committed chunk")

    except RuntimeError as error:
        warehouse.rollback()
        print("Expected failure:", error)

    counts, watermark = get_test_results(warehouse)

    print("After failure:", counts)
    print("Watermark:", watermark)

    assert counts == (2, 2)
    assert watermark.year == 2026
    assert watermark.month == 11
    assert watermark.day == 22

    print("\nTEST 3: Retry both chunks")

    first_retry = load_chunk(warehouse, FIRST_CHUNK)
    warehouse.commit()

    second_retry = load_chunk(warehouse, SECOND_CHUNK)
    warehouse.commit()

    print("First chunk processed:", first_retry)
    print("Second chunk processed:", second_retry)

    print("\nTEST 4: Advance watermark after successful retry")

    cursor = warehouse.cursor()

    cursor.execute(f"""
        UPDATE {WATERMARK_TABLE}
        SET last_successful_updated_at = %s
        WHERE table_name = 'order_items';
    """, (NEW_WATERMARK,))

    warehouse.commit()
    cursor.close()

    counts, watermark = get_test_results(warehouse)

    print("Final total, distinct:", counts)
    print("Final watermark:", watermark)

    assert counts == (4, 4)
    assert watermark.isoformat().startswith("2026-11-24")

    print("\nALL RECOVERY TEST ASSERTIONS PASSED")

except Exception:
    if warehouse:
        warehouse.rollback()

    raise

finally:
    if warehouse:
        warehouse.close()

    print("Database connection closed.")
