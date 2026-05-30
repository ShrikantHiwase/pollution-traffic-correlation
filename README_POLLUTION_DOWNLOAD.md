# Bangalore Pollution Data Download

Two options for downloading pollution data from the **Central Pollution Control Board (CPCB)**:

| Script | Resolution | API Key | Best For |
|--------|------------|---------|----------|
| `download_bangalore_pollution_15min.py` | **15 minutes** | None | Traffic–pollution correlation (recommended) |
| `download_bangalore_pollution.py` | Hourly | data.gov.in | Quick real-time snapshot |

---

## 15-Minute Data (Recommended for Your Project)

CPCB CAAQM stations collect data every **15 minutes**. Hourly data loses critical resolution for correlating with traffic patterns.

### Step 1: Get Station IDs

Run the discovery script (may not find all stations automatically):

```bash
python discover_bangalore_stations.py
```

**Manual method** (most reliable):

1. Go to [CPCB CAAQM Data Repository](https://app.cpcbccr.com/ccr/#/caaqm-dashboard-all/caaqm-landing/data)
2. Select **State: Karnataka**, **City: Bengaluru**
3. Open DevTools (F12) → **Network** tab
4. Select a station (e.g. "BTM Layout, Bengaluru - CPCB"), click **Submit**
5. Find the `fetch_table_data` request → decode the base64 payload
6. Copy the `station` value (e.g. `site_283`)
7. Edit `download_bangalore_pollution_15min.py` and update `BANGALORE_STATIONS` with your IDs

### Step 2: Download 15-Minute Data

```bash
pip install -r requirements.txt
python download_bangalore_pollution_15min.py --from 01-11-2025 --to 14-11-2025 --output .
```

**CPCB limits:** ~1 week of 15-min data per request; the script fetches in 7-day chunks automatically.

### Output (15-min)

- **Format:** CSV
- **Filename:** `bangalore_pollution_15min_YYYYMMDD_HHMMSS.csv`
- **Columns:** station, from_date, from_time, to_date, to_time, PM2.5, PM10, NO, NO2, NOx, NH3, SO2, CO, Ozone, etc.

---

## Hourly Data (Alternative)

Uses the data.gov.in API. Requires a free API key.

### Prerequisites

- Register at [data.gov.in](https://www.data.gov.in/)
- Get API key from [CPCB AQI API](https://www.data.gov.in/resource/real-time-air-quality-index-various-locations#api)

### Usage

```powershell
$env:DATA_GOV_IN_API_KEY = "your_api_key"
python download_bangalore_pollution.py
```

---

## Bangalore Stations (Your Traffic Data)

- Jayanagar 5th Block (KSPCB)
- Kasturi Nagar (KSPCB)
- Bapuji Nagar (KSPCB)
- BTM Layout (CPCB)
- Hebbal (KSPCB)

---

## Troubleshooting

| Error | Solution |
|-------|----------|
| No data returned (15-min) | Verify station IDs in CPCB portal; update `BANGALORE_STATIONS` |
| 403 Forbidden (hourly) | Invalid API key; verify at data.gov.in |
| Connection timeout | Check internet; retry; CPCB servers can be slow |
