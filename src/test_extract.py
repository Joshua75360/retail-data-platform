
from extract import extract_all_tables

# Extract all seven source tables
data = extract_all_tables()

print("\n========== EXTRACTION SUMMARY ==========")

for table_name, table_data in data.items():

    total_records = len(table_data["rows"])

    print(f"{table_name}: {total_records} records")

print("\nExtraction test completed.")
