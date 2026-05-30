"""
Download 15-MINUTE interval pollution data for Bangalore monitoring stations from CPCB CCR.
Uses the CPCB CAAQM Data Repository API - NO API key required.

Data source: https://app.cpcbccr.com/ccr/#/caaqm-dashboard-all/caaqm-landing/data
CPCB CAAQM stations collect data every 15 minutes. Hourly data would lose critical resolution
for traffic-pollution correlation analysis.
"""

import base64
import csv
import json
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
import os
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, Tuple

import requests

# CPCB CCR CAAQM Data API
CPCB_API = "https://app.cpcbccr.com/caaqms/fetch_table_data"

HEADERS = {
    "Origin": "https://app.cpcbccr.com",
    "Accept": "application/json, text/plain, */*",
    "Content-Type": "application/x-www-form-urlencoded",
    "Referer": "https://app.cpcbccr.com/ccr/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}

# Parameter IDs (CPCB CCR format)
PARAM_IDS = {
    "PM2.5": "parameter_193",
    "PM10": "parameter_215",
    "NO": "parameter_226",
    "NO2": "parameter_194",
    "NOx": "parameter_225",
    "NH3": "parameter_311",
    "SO2": "parameter_312",
    "CO": "parameter_203",
    "Ozone": "parameter_222",
}

# Bangalore stations - map your traffic data station names to CPCB site IDs
# Get site IDs from: https://app.cpcbccr.com/ccr/#/caaqm-dashboard-all/caaqm-landing/data
# Select Karnataka > Bengaluru, open DevTools Network tab, click Submit, copy station ID from request
BANGALORE_STATIONS = [
    {"site": "site_283", "name": "BTM Layout, Bengaluru - CPCB"},
    {"site": "site_284", "name": "Jayanagar 5th Block, Bengaluru - KSPCB"},
    {"site": "site_285", "name": "Kasturi Nagar, Bengaluru - KSPCB"},
    {"site": "site_286", "name": "Bapuji Nagar, Bengaluru - KSPCB"},
    {"site": "site_287", "name": "Hebbal, Bengaluru - KSPCB"},
]
# NOTE: The site IDs above are placeholders. You MUST get actual IDs from the CPCB portal.
# Edit this list after running: python discover_bangalore_stations.py


def _build_payload(
    state: str,
    city: str,
    station: str,
    from_date: str,
    to_date: str,
    criteria: str = "15 Minute",
) -> str:
    """Build base64-encoded payload for CPCB CCR API."""
    params_list = [
        {"id": i, "itemName": name, "itemValue": pid}
        for i, (name, pid) in enumerate(PARAM_IDS.items())
    ]
    params_ids = list(PARAM_IDS.values())
    param_names = list(PARAM_IDS.keys())

    payload = {
        "draw": 1,
        "columns": [{"data": 0, "name": "", "searchable": True, "orderable": False, "search": {"value": "", "regex": False}}],
        "order": [],
        "start": 0,
        "length": 10000,
        "search": {"value": "", "regex": False},
        "filtersToApply": {
            "parameter_list": params_list,
            "criteria": criteria,
            "reportFormat": "Tabular",
            "fromDate": from_date,
            "toDate": to_date,
            "state": state,
            "city": city,
            "station": station,
            "parameter": params_ids,
            "parameterNames": param_names,
        },
        "pagination": 1,
    }
    json_str = json.dumps(payload, separators=(",", ":"))
    return base64.b64encode(json_str.encode("utf-8")).decode("utf-8")


def fetch_station_data(
    state: str,
    city: str,
    station: str,
    from_date: datetime,
    to_date: datetime,
    criteria: str = "15 Minute",
) -> List[dict]:
    """
    Fetch 15-minute pollution data for one station and date range.
    CPCB limits: ~1 week of 15-min data per request.
    """
    from_str = from_date.strftime("%d-%m-%Y") + " T00:00:00Z"
    to_str = to_date.strftime("%d-%m-%Y") + " T23:59:59Z"

    encoded = _build_payload(state, city, station, from_str, to_str, criteria)

    try:
        resp = requests.post(
            CPCB_API,
            headers=HEADERS,
            data=encoded,
            timeout=60,
            verify=False,
        )
        resp.raise_for_status()
        data = resp.json()
    except requests.RequestException as e:
        raise RuntimeError(f"API request failed for {station}: {e}") from e

    if data.get("status") == "failed":
        return []

    try:
        body = data.get("data", {}).get("tabularData", {}).get("bodyContent", [])
    except (TypeError, AttributeError):
        return []

    records = []
    for row in body:
        from_parts = str(row.get("from date", "")).split(" - ", 1)
        to_parts = str(row.get("to date", "")).split(" - ", 1)
        from_dt = from_parts[0].strip() if from_parts else ""
        from_tm = from_parts[1].strip() if len(from_parts) > 1 else ""
        to_dt = to_parts[0].strip() if to_parts else ""
        to_tm = to_parts[1].strip() if len(to_parts) > 1 else ""

        rec = {
            "station": station,
            "from_date": from_dt,
            "from_time": from_tm,
            "to_date": to_dt,
            "to_time": to_tm,
        }
        for param in PARAM_IDS:
            val = row.get(param)
            rec[param] = float(val) if val is not None and str(val).replace(".", "").replace("-", "").isdigit() else None
        records.append(rec)

    return records


def download_bangalore_15min(
    from_date: str,
    to_date: str,
    stations: Optional[List[dict]] = None,
    output_dir: str = ".",
    state: str = "Karnataka",
    city: str = "Bengaluru",
) -> Tuple[str, int]:
    """
    Download 15-minute pollution data for Bangalore stations.

    Args:
        from_date: Start date (DD-MM-YYYY)
        to_date: End date (DD-MM-YYYY)
        stations: List of {site, name} dicts; defaults to BANGALORE_STATIONS
        output_dir: Output directory
        state: State name (default Karnataka)
        city: City name (default Bengaluru)

    Returns:
        (output_path, record_count)
    """
    stations = stations or BANGALORE_STATIONS
    start = datetime.strptime(from_date, "%d-%m-%Y")
    end = datetime.strptime(to_date, "%d-%m-%Y")

    all_records = []
    chunk_days = 7  # CPCB recommends ~1 week per 15-min request

    for st in stations:
        site_id = st.get("site") or st.get("site_id")
        name = st.get("name", site_id)
        print(f"  Fetching {name} ({site_id})...")

        current = start
        while current <= end:
            chunk_end = min(current + timedelta(days=chunk_days), end)
            try:
                recs = fetch_station_data(state, city, site_id, current, chunk_end)
                all_records.extend(recs)
                if recs:
                    print(f"    {current.strftime('%d-%m-%Y')} to {chunk_end.strftime('%d-%m-%Y')}: {len(recs)} records")
            except Exception as e:
                print(f"    Warning: {e}")
            current = chunk_end + timedelta(days=1)
            time.sleep(2)  # Be kind to CPCB servers

    if not all_records:
        raise RuntimeError(
            "No data returned. Verify station IDs at "
            "https://app.cpcbccr.com/ccr/#/caaqm-dashboard-all/caaqm-landing/data "
            "and run discover_bangalore_stations.py to get correct IDs."
        )

    Path(output_dir).mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = os.path.join(output_dir, f"bangalore_pollution_15min_{timestamp}.csv")

    columns = ["station", "from_date", "from_time", "to_date", "to_time"] + list(PARAM_IDS.keys())
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(all_records)

    return output_path, len(all_records)


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Download 15-min Bangalore pollution data from CPCB CCR")
    parser.add_argument("--from", dest="from_date", required=True, help="Start date (DD-MM-YYYY)")
    parser.add_argument("--to", dest="to_date", required=True, help="End date (DD-MM-YYYY)")
    parser.add_argument("--output", "-o", default=".", help="Output directory")
    args = parser.parse_args()

    print("=" * 60)
    print("Bangalore 15-Minute Pollution Data Downloader")
    print("=" * 60)
    print(f"\nDate range: {args.from_date} to {args.to_date}")
    print("\nFetching from CPCB CCR (15-minute resolution)...\n")

    try:
        output_path, count = download_bangalore_15min(
            args.from_date, args.to_date, output_dir=args.output
        )
        print(f"\nSuccess! Saved {count} records to:\n  {output_path}")
    except Exception as e:
        print(f"\nError: {e}")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
