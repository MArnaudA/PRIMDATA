"""Parse SIRI JSON response and write a flattened CSV of all EstimatedCalls."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from datetime import datetime


def first_value(arr: Any) -> Optional[str]:
    if isinstance(arr, list) and arr:
        first = arr[0]
        if isinstance(first, dict) and "value" in first:
            return first["value"]
        return str(first)
    return None


def join_list(arr: Any, sep: str = ", ") -> Optional[str]:
    if not arr:
        return None
    if isinstance(arr, list):
        out = []
        for v in arr:
            if isinstance(v, dict) and "value" in v:
                out.append(str(v["value"]))
            else:
                out.append(str(v))
        return sep.join(out)
    return str(arr)

def extract_rows(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []

    siri = data.get("Siri", {})
    service = siri.get("ServiceDelivery", {})
    producer = service.get("ProducerRef")
    response_ts = service.get("ResponseTimestamp")

    etd_list = service.get("EstimatedTimetableDelivery") or []
    for etd in etd_list:
        # Each EstimatedTimetableDelivery may contain EstimatedJourneyVersionFrame
        frames = etd.get("EstimatedJourneyVersionFrame") or []
        for frame in frames:
            journeys = frame.get("EstimatedVehicleJourney") or []
            for journey in journeys:
                # parent/journey-level fields
                journey_recorded = journey.get("RecordedAtTime")
                line_ref = (journey.get("LineRef") or {}).get("value")
                dated_ref = (journey.get("DatedVehicleJourneyRef") or {}).get("value")
                direction_ref = (journey.get("DirectionRef") or {}).get("value") if isinstance(journey.get("DirectionRef"), dict) else journey.get("DirectionRef")
                vehicle_mode = join_list(journey.get("VehicleMode"))
                vehicle_features = join_list(journey.get("VehicleFeatureRef"))
                published_line = first_value(journey.get("PublishedLineName"))
                destination_ref = (journey.get("DestinationRef") or {}).get("value")
                destination_name = first_value(journey.get("DestinationName"))
                operator_ref = (journey.get("OperatorRef") or {}).get("value")
                journey_note = join_list(journey.get("JourneyNote"))
                vehicle_journey_name = first_value(journey.get("VehicleJourneyName"))

                estimated_calls = (journey.get("EstimatedCalls") or {}).get("EstimatedCall") or []
                if not estimated_calls:
                    # still output a row for the journey with empty call fields
                    rows.append({
                        "ProducerRef": producer,
                        "ResponseTimestamp": response_ts,
                        "Journey_RecordedAtTime": journey_recorded,
                        "LineRef": line_ref,
                        "DatedVehicleJourneyRef": dated_ref,
                        "DirectionRef": direction_ref,
                        "VehicleMode": vehicle_mode,
                        "VehicleFeatureRef": vehicle_features,
                        "PublishedLineName": published_line,
                        "DestinationRef": destination_ref,
                        "DestinationName": destination_name,
                        "OperatorRef": operator_ref,
                        "JourneyNote": journey_note,
                        "VehicleJourneyName": vehicle_journey_name,
                        # call fields empty
                        "Call_StopPointRef": None,
                        "Call_ExpectedDepartureTime": None,
                        "Call_ExpectedArrivalTime": None,
                        "Call_AimedDepartureTime": None,
                        "Call_AimedArrivalTime": None,
                        "Call_DeparturePlatformName": None,
                        "Call_ArrivalPlatformName": None,
                        "Call_DepartureStatus": None,
                        "Call_ArrivalStatus": None,
                        "Call_DestinationDisplay": None,
                        "Call_ArrivalProximityText": None,
                    })
                else:
                    for call in estimated_calls:
                        stop_ref = (call.get("StopPointRef") or {}).get("value")
                        expected_dep = call.get("ExpectedDepartureTime")
                        expected_arr = call.get("ExpectedArrivalTime")
                        aimed_dep = call.get("AimedDepartureTime")
                        aimed_arr = call.get("AimedArrivalTime")
                        dep_platform = (call.get("DeparturePlatformName") or {}).get("value") if isinstance(call.get("DeparturePlatformName"), dict) else None
                        arr_platform = (call.get("ArrivalPlatformName") or {}).get("value") if isinstance(call.get("ArrivalPlatformName"), dict) else None
                        dep_status = call.get("DepartureStatus")
                        arr_status = call.get("ArrivalStatus")
                        dest_display = join_list(call.get("DestinationDisplay"))
                        arrival_proximity = (call.get("ArrivalProximityText") or {}).get("value") if isinstance(call.get("ArrivalProximityText"), dict) else None

                        rows.append({
                            "ProducerRef": producer,
                            "ResponseTimestamp": response_ts,
                            "Journey_RecordedAtTime": journey_recorded,
                            "LineRef": line_ref,
                            "DatedVehicleJourneyRef": dated_ref,
                            "DirectionRef": direction_ref,
                            "VehicleMode": vehicle_mode,
                            "VehicleFeatureRef": vehicle_features,
                            "PublishedLineName": published_line,
                            "DestinationRef": destination_ref,
                            "DestinationName": destination_name,
                            "OperatorRef": operator_ref,
                            "JourneyNote": journey_note,
                            "VehicleJourneyName": vehicle_journey_name,
                            # call fields
                            "Call_StopPointRef": stop_ref,
                            "Call_ExpectedDepartureTime": expected_dep,
                            "Call_ExpectedArrivalTime": expected_arr,
                            "Call_AimedDepartureTime": aimed_dep,
                            "Call_AimedArrivalTime": aimed_arr,
                            "Call_DeparturePlatformName": dep_platform,
                            "Call_ArrivalPlatformName": arr_platform,
                            "Call_DepartureStatus": dep_status,
                            "Call_ArrivalStatus": arr_status,
                            "Call_DestinationDisplay": dest_display,
                            "Call_ArrivalProximityText": arrival_proximity,
                        })

    return rows


def write_csv(rows: List[Dict[str, Any]], output_path: Path) -> None:
    if not rows:
        print("No rows to write.")
        return

    # Determine columns from first row to keep deterministic order
    columns = list(rows[0].keys())

    with output_path.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        for r in rows:
            # convert any non-primitive to string
            safe_row = {k: ("" if v is None else v) for k, v in r.items()}
            writer.writerow(safe_row)


def extract_and_write_csv_file(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Accept a parsed JSON dict (not a file) and return extracted rows."""
    if not isinstance(data, dict):
        raise TypeError("extract_and_write_csv_file expects a dict (parsed JSON).")
    rows = extract_rows(data)
    return rows



if __name__ == "__main__":
    with open("../../../data/raw/20251105T213258_rerA.json", "r", encoding="utf-8") as json_file:
        rows = extract_and_write_csv_file(json_file)
        print(f"Extracted {len(rows)} rows.")
        print(rows[:2])  # print first 2 rows for inspection