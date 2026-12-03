
import psycopg2
from incremental_pipeline import connect_with_retry

attempt_counter = 0


def simulate_failed_connection():
    global attempt_counter
    attempt_counter += 1

    print(f"Simulated connection attempt: {attempt_counter}")

    raise psycopg2.OperationalError(
        "Simulated database connection failure."
    )


def main():
    try:
        connect_with_retry(
            simulate_failed_connection,
            "Test database"
        )

    except psycopg2.Error:
        print("\nRetry test completed.")
        print(f"Total attempts: {attempt_counter}")

        if attempt_counter == 3:
            print("PASS: Connection was attempted exactly three times.")
        else:
            print("FAIL: Unexpected number of attempts.")
            raise SystemExit(1)


if __name__ == "__main__":
    main()
