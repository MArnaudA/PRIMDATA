from dotenv import load_dotenv
import requests
import json
import os
from datetime import datetime
from pathlib import Path


# 1. API Endpoint Details
HOST = "https://prim.iledefrance-mobilites.fr"
BASE_PATH = "/marketplace"
ENDPOINT = "/requete-ligne"
API_URL = f"{HOST}{BASE_PATH}{ENDPOINT}"

# 2. Authentication
load_dotenv()  
API_KEY = os.getenv("PRIM_API_KEY", "") 

# 3. Required Query Parameter

LINE_REFERENCE = "STIF:Line::C01742:" # RER A Line ref

def write_json_file(data, file_path):
    try:
        with file_path.open("w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=4)
    except TypeError:
        with file_path.open("w", encoding="utf-8") as f:
            f.write(str(data))

# --- API Call Function ---

def get_line_schedule(line_ref: str, api_token: str):
    """
    Calls the Île-de-France Mobilités API to get the real-time schedule for a line.
    
    Args:
        line_ref (str): The 'CodifLigne' identifier of the line (e.g., 'STIF:Line::C01742:').
        api_token (str): The API key/token value.
        
    Returns:
        dict: The parsed JSON response from the API, or an error dictionary.
    """
    
    # Set the custom HTTP header for authentication
    headers = {
        "Accept": "application/json",
        "apiKey": api_token 
    }
    
    # Set the required query parameter
    params = {
        "LineRef": line_ref
    }
    
    print(f"Calling API URL: {API_URL}")
    print(f"Parameters: {params}")
    print("Execution time:", datetime.now().strftime("%Y%m%dT%H%M%S"))

    try:
        # Make the GET request
        response = requests.get(
            API_URL, 
            headers=headers, 
            params=params, 
            timeout=15  # Set a timeout for the request
        )
        
        # Check for HTTP errors (4xx or 5xx)
        response.raise_for_status()
        
        # Return the parsed JSON content
        data = response.json()

        line_names = {
            "STIF:Line::C01742:": "RER_A",
            "STIF:Line::C01743:": "RER_B",
            "STIF:Line::C01727:": "RER_C",
            "STIF:Line::C01728:": "RER_D",
            "STIF:Line::C01729:": "RER_E",
        }

        # Persist raw JSON to disk
        timestamp = datetime.now().strftime("%Y%m%dT%H%M%S")
        filename = f"{timestamp}_{line_names[line_ref]}.json"
        raw_dir = Path("../../../data/raw")
        raw_dir.mkdir(parents=True, exist_ok=True)
        file_path = raw_dir / filename

        write_json_file(data, file_path)

        return data, file_path

    except requests.exceptions.HTTPError as errh:
        return {"error": "HTTP Error", "message": str(errh), "status_code": response.status_code}
    except requests.exceptions.ConnectionError as errc:
        return {"error": "Connection Error", "message": str(errc)}
    except requests.exceptions.Timeout as errt:
        return {"error": "Timeout Error", "message": str(errt)}
    except requests.exceptions.RequestException as err:
        return {"error": "Unknown Error", "message": str(err)}
    except json.JSONDecodeError:
        return {"error": "JSON Decode Error", "message": "API returned non-JSON response.", "raw_response": response.text[:200]}




# --- Execution ---

if __name__ == "__main__":        
    schedule_data, file_path = get_line_schedule(LINE_REFERENCE, API_KEY)

    # A successful response is typically a dictionary
    if isinstance(schedule_data, dict) and "error" not in schedule_data:
        print("API call appears successful.")
        print(f"Raw data saved to: {file_path}")
    else:
        print("API call failed or returned an error.")