"""
Discover Bangalore station IDs for CPCB CCR.
Run this to get the correct site_xxx IDs, then update BANGALORE_STATIONS in
download_bangalore_pollution_15min.py.
"""

import base64
import json
import urllib3
import requests

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# CPCB CCR endpoints
YEAR_SUMMARY_URL = "https://app.cpcbccr.com/caaqms/Year_summarization"

HEADERS = {
    "Origin": "https://app.cpcbccr.com",
    "Accept": "application/json",
    "Content-Type": "application/x-www-form-urlencoded",
    "Referer": "https://app.cpcbccr.com/ccr/",
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
}


def get_stations_for_city(state: str, city: str) -> list:
    """
    Try to get station list. The Year_summarization API needs a station_id,
    so we try common Bengaluru site ID patterns.
    """
    # Known Bengaluru station IDs (from various sources - verify at CPCB portal)
    # Try fetching year summary for each - if we get data, the ID exists
    candidates = [
        "site_283",   # BTM Layout (CPCB) - common pattern
        "site_284", "site_285", "site_286", "site_287", "site_288", "site_289",
        "site_5090", "site_5091", "site_5092",  # Karnataka range
        "site_5335", "site_5336", "site_5337",  # Another possible range
    ]

    found = []
    for site_id in candidates:
        query = {"state": state, "city": city, "station_id": site_id}
        data = base64.b64encode(json.dumps(query).encode()).decode()
        try:
            resp = requests.post(YEAR_SUMMARY_URL, headers=HEADERS, data=data, timeout=15, verify=False)
            if resp.status_code == 200:
                j = resp.json()
                if j and "data" in str(j).lower():
                    found.append(site_id)
                    print(f"  Found: {site_id}")
        except Exception:
            pass

    return found


def main():
    print("=" * 60)
    print("Bangalore Station ID Discovery")
    print("=" * 60)
    print("\nAttempting to discover Bengaluru station IDs from CPCB CCR...")
    print("(If this fails, get IDs manually - see instructions below)\n")

    found = get_stations_for_city("Karnataka", "Bengaluru")

    if found:
        print(f"\nDiscovered {len(found)} station(s): {found}")
        print("\nUpdate BANGALORE_STATIONS in download_bangalore_pollution_15min.py:")
        for sid in found:
            print(f'    {{"site": "{sid}", "name": "Station name from CPCB portal"}},')
    else:
        print("\nCould not auto-discover. Get station IDs manually:")
        print("  1. Go to https://app.cpcbccr.com/ccr/#/caaqm-dashboard-all/caaqm-landing/data")
        print("  2. Select State: Karnataka, City: Bengaluru")
        print("  3. Open browser DevTools (F12) > Network tab")
        print("  4. Select a station from dropdown, click Submit")
        print("  5. Find 'fetch_table_data' request > Payload > decode base64")
        print("  6. Copy the 'station' value (e.g. site_283)")
        print("  7. Edit download_bangalore_pollution_15min.py and update BANGALORE_STATIONS")


if __name__ == "__main__":
    main()
