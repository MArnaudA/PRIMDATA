from dotenv import load_dotenv
import os
from call_api import get_line_schedule
from parse_response import extract_and_write_csv_file
from ingest_data import ingest_csv_file_to_bigquery


HOST = "https://prim.iledefrance-mobilites.fr"
BASE_PATH = "/marketplace"
ENDPOINT = "/requete-ligne"
API_URL = f"{HOST}{BASE_PATH}{ENDPOINT}"

load_dotenv()
API_KEY = os.getenv("PRIM_API_KEY", "")

LINE_REFERENCE = [  "STIF:Line::C01742:", # RER A Line ref
                    "STIF:Line::C01743:", # RER B Line ref
                    "STIF:Line::C01727:", # RER C Line ref
                    "STIF:Line::C01728:", # RER D Line ref,
                    "STIF:Line::C01729:"  # RER E Line ref 
                ]


def main():
    for line_ref in LINE_REFERENCE:
        # Step 1: Call the API to get schedule data
        json_data, _ = get_line_schedule(line_ref, API_KEY)

        # Step 2: Parse the SIRI JSON response
        parsed_data = extract_and_write_csv_file(json_data)

        # Step 3: Ingest the parsed data into BigQuery
        ingest_csv_file_to_bigquery(parsed_data)

if __name__ == "__main__":
    main()