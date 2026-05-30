"""
Download pollution data for Bangalore city monitoring stations from CPCB (Central Pollution Control Board).
Uses the data.gov.in API - requires a free API key.

Get your API key:
1. Register at https://www.data.gov.in/
2. Go to https://www.data.gov.in/resource/real-time-air-quality-index-various-locations#api
3. Request and copy your API key
"""

import csv
import os
from datetime import datetime
from pathlib import Path
from typing import Tuple

import requests

# CPCB Real-Time Air Quality Index API (data.gov.in)
API_BASE = "https://api.data.gov.in/resource/3b01bcb8-0b14-4abf-b6f2-c1bfd384ba69"

# Bangalore monitoring stations from your traffic data
BANGALORE_STATIONS = [
    "Jayanagar 5th Block, Bengaluru - KSPCB",
    "Kasturi Nagar, Bengaluru - KSPCB",
    "Bapuji Nagar, Bengaluru - KSPCB",
    "BTM Layout, Bengaluru - CPCB",
    "Hebbal, Bengaluru - KSPCB",
]


def download_pollution_data(api_key: str, output_dir: str = ".") -> Tuple[str, int]:
    """
    Download pollution data for all Bangalore monitoring stations.
    
    Args:
        api_key: Your data.gov.in API key
        output_dir: Directory to save the CSV file
        
    Returns:
        Tuple of (output_path, record_count)
    """
    if not api_key:
        raise ValueError(
            "API key required. Get one at: "
            "https://www.data.gov.in/resource/real-time-air-quality-index-various-locations#api"
        )

    all_records = []
    
    # Try both city name variants (API may use either)
    for city_filter in ["Bengaluru", "Bangalore"]:
        params = {
            "api-key": api_key,
            "format": "json",
            "filters[city]": city_filter,
            "limit": 1000,  # Max records per request
            "offset": 0,
        }
        
        while True:
            try:
                response = requests.get(API_BASE, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
            except requests.RequestException as e:
                raise RuntimeError(f"API request failed: {e}") from e
            except ValueError as e:
                raise RuntimeError(f"Invalid API response: {e}") from e

            records = data.get("records", [])
            if not records:
                break
                
            all_records.extend(records)
            
            if len(records) < 1000:
                break
            params["offset"] += 1000

    if not all_records:
        raise RuntimeError(
            "No data returned. Check your API key and that Bangalore stations "
            "are reporting. Try: https://airquality.cpcb.gov.in/AQI_India/"
        )

    # Deduplicate by (station, pollutant, last_update)
    seen = set()
    unique_records = []
    for r in all_records:
        key = (r.get("station"), r.get("pollutant_id"), r.get("last_update"))
        if key not in seen:
            seen.add(key)
            unique_records.append(r)

    # Define column order
    columns = [
        "country", "state", "city", "station", "last_update",
        "latitude", "longitude", "pollutant_id",
        "pollutant_min", "pollutant_max", "pollutant_avg"
    ]

    # Ensure output directory exists
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(output_dir, f"bangalore_pollution_{timestamp}.csv")

    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(unique_records)

    return output_path, len(unique_records)


def main():
    # Get API key from environment variable (recommended) or prompt
    api_key = os.environ.get("DATA_GOV_IN_API_KEY")
    
    if not api_key:
        print("=" * 60)
        print("Bangalore Pollution Data Downloader")
        print("=" * 60)
        print("\nGet a free API key at:")
        print("  https://www.data.gov.in/resource/real-time-air-quality-index-various-locations#api")
        print("\nThen either:")
        print("  1. Set environment variable: DATA_GOV_IN_API_KEY=your_key")
        print("  2. Or enter it when prompted below")
        print()
        api_key = input("Enter your data.gov.in API key: ").strip()

    try:
        output_path, record_count = download_pollution_data(api_key)
        print(f"\nSuccess! Data saved to: {output_path}")
        print(f"Records downloaded: {record_count}")
    except Exception as e:
        print(f"\nError: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
