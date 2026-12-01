"""
Optional: swap the SYNTHETIC national_indicators.csv for REAL annual series
from the World Bank Indicators API (keyless JSON, no account needed).

    python3 data/fetch_world_bank.py            # writes data/processed/national_indicators_worldbank.csv

Needs internet access to api.worldbank.org. If the request fails (offline,
firewall) the script exits with a clear message and changes nothing, so the
course keeps working on the bundled synthetic file.

The two indicators below were confirmed to exist for Rwanda (RWA):
  NY.GDP.MKTP.KD.ZG  GDP growth (annual %)
  SL.UEM.TOTL.ZS     Unemployment, total (% of labour force, modelled ILO)
Add more codes to INDICATORS to extend it (browse data.worldbank.org).
Real data is annual, so downstream notebooks that assume quarterly data
need `freq=1` / `frequency = 1` instead of 4.
"""
import sys
from pathlib import Path

import pandas as pd
import requests

COUNTRY = "RWA"
INDICATORS = {
    "NY.GDP.MKTP.KD.ZG": "gdp_growth_pct",
    "SL.UEM.TOTL.ZS": "unemployment_rate_pct",
}
OUT = Path(__file__).resolve().parent / "processed" / "national_indicators_worldbank.csv"


def fetch(code):
    url = f"https://api.worldbank.org/v2/country/{COUNTRY}/indicator/{code}"
    r = requests.get(url, params={"format": "json", "per_page": 200}, timeout=20)
    r.raise_for_status()
    payload = r.json()
    if len(payload) < 2 or not payload[1]:
        raise ValueError(f"empty response for {code}")
    s = pd.Series({int(x["date"]): x["value"] for x in payload[1]}, name=INDICATORS[code])
    return s


def main():
    try:
        df = pd.concat([fetch(c) for c in INDICATORS], axis=1).sort_index()
    except Exception as e:  # network, proxy, schema change ...
        sys.exit(f"Could not reach the World Bank API ({e}). Keeping the bundled synthetic data.")
    df.index.name = "year"
    df.dropna(how="all").to_csv(OUT)
    print(f"Wrote {OUT} ({len(df)} rows, {df.index.min()}-{df.index.max()})")


if __name__ == "__main__":
    main()
