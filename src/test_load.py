
from extract import extract_all_tables
from load import load_all_tables

print("\nStarting extraction...")

data = extract_all_tables()

print("\nStarting warehouse loading...")

load_all_tables(data)

print("\nETL extraction and loading test completed.")
