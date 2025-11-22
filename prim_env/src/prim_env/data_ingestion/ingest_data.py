from google.cloud import bigquery
import json
import csv
from typing import Iterable

# Initialize the BigQuery Client once globally or within the function
client = bigquery.Client()

# Define your target table details
PROJECT_ID = "primdata"
DATASET_ID = "donnees_ligne_raw"
TABLE_ID = "api_data_table"
TABLE_REF = f"{PROJECT_ID}.{DATASET_ID}.{TABLE_ID}"

def ingest_csv_file_to_bigquery(csv_file_path: str, delimiter: str = ",", encoding: str = "utf-8-sig", batch_size: int = 500):
    """
    Reads a local CSV file and streams rows into BigQuery using client.insert_rows_json.

    :param csv_file_path: Path to the CSV file.
    :param delimiter: CSV delimiter (default ',').
    :param encoding: File encoding (default 'utf-8').
    :param batch_size: Number of rows to send per BigQuery insert call.
    """
    try:
        with open(csv_file_path, mode="r", encoding=encoding, newline="") as f:
            reader = csv.DictReader(f, delimiter=delimiter)
            # Ensure there is at least a header
            if reader.fieldnames is None:
                print("CSV file has no header row. Aborting.")
                return

            def batched_iterable(iterable: Iterable[dict], size: int):
                batch = []
                for item in iterable:
                    batch.append(item)
                    if len(batch) >= size:
                        yield batch
                        batch = []
                if batch:
                    yield batch

            total_inserted = 0
            for batch in batched_iterable(reader, batch_size):
                # Optionally normalize empty strings to None:
                normalized = [
                    {k: (v if v != "" else None) for k, v in row.items()}
                    for row in batch
                ]

                errors = client.insert_rows_json(table=TABLE_REF, json_rows=normalized)
                if errors:
                    print(f"Errors inserting batch (size={len(batch)}): {errors}")
                    # Continue on errors or implement retry logic here
                else:
                    total_inserted += len(batch)

            print(f"Ingestion finished. Total successfully inserted rows: {total_inserted}")

    except FileNotFoundError:
        print(f"CSV file not found: {csv_file_path}")
    except Exception as e:
        print(f"Unexpected error while ingesting CSV: {e}")

if __name__ == "__main__":
    ingest_csv_file_to_bigquery("../../../data/parsed/20251122T184315_rerA.csv")