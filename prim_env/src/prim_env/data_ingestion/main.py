from dotenv import load_dotenv
import os
from call_api import get_line_schedule
from parse_response import extract_and_write_csv_file
# from ingest_data import ingest_csv_file_to_bigquery


HOST = "https://prim.iledefrance-mobilites.fr"
BASE_PATH = "/marketplace"
ENDPOINT = "/requete-ligne"
API_URL = f"{HOST}{BASE_PATH}{ENDPOINT}"

load_dotenv()
API_KEY = os.getenv("PRIM_API_KEY", "")

LINE_REFERENCE = "STIF:Line::C01742:" # RER A Line ref

def main():
    # Step 1: Call the API to get schedule data
    _, source_file_path = get_line_schedule(LINE_REFERENCE, API_KEY)

    # Step 2: Parse the SIRI JSON response
    parsed_data = extract_and_write_csv_file(source_file_path, f"{source_file_path.stem}.csv")

    # Step 3: Ingest the parsed data into BigQuery
    # ingest_csv_file_to_bigquery(parsed_data)

if __name__ == "__main__":
    main()