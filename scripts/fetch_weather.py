"""Download daily weather (2006-01-01 .. 2026-11-30) for one main city per state from the
Open-Meteo historical archive (free, no key). One request per city, cached in data/raw/weather/.

Simplification (documented in the README): each state's weather = its capital or main
load-centre city. Large states have very different climates inside them.

Run:  .venv/Scripts/python scripts/fetch_weather.py
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "weather"
START, END = "2006-01-01", "2026-11-30"
URL = "https://archive-api.open-meteo.com/v1/archive"
DAILY = "temperature_2m_max,temperature_2m_mean,temperature_2m_min,precipitation_sum"

# state -> (city, lat, lon). Capital, or the main load centre where that is clearly larger.
CITIES = {
    "Andhra Pradesh": ("Vijayawada", 16.51, 80.65),
    "Arunachal Pradesh": ("Itanagar", 27.08, 93.61),
    "Assam": ("Guwahati", 26.14, 91.74),
    "Bihar": ("Patna", 25.59, 85.14),
    "Chandigarh": ("Chandigarh", 30.73, 76.78),
    "Chhattisgarh": ("Raipur", 21.25, 81.63),
    "Delhi": ("New Delhi", 28.61, 77.21),
    "Goa": ("Panaji", 15.49, 73.83),
    "Gujarat": ("Ahmedabad", 23.03, 72.58),
    "Haryana": ("Rohtak", 28.90, 76.61),
    "Himachal Pradesh": ("Shimla", 31.10, 77.17),
    "Jammu and Kashmir": ("Srinagar", 34.08, 74.80),
    "Jharkhand": ("Ranchi", 23.34, 85.31),
    "Karnataka": ("Bengaluru", 12.97, 77.59),
    "Kerala": ("Thiruvananthapuram", 8.52, 76.94),
    "Ladakh": ("Leh", 34.15, 77.58),
    "Madhya Pradesh": ("Bhopal", 23.26, 77.41),
    "Maharashtra": ("Mumbai", 19.08, 72.88),
    "Manipur": ("Imphal", 24.82, 93.94),
    "Meghalaya": ("Shillong", 25.58, 91.89),
    "Mizoram": ("Aizawl", 23.73, 92.72),
    "Nagaland": ("Kohima", 25.67, 94.11),
    "Odisha": ("Bhubaneswar", 20.30, 85.82),
    "Puducherry": ("Puducherry", 11.94, 79.81),
    "Punjab": ("Ludhiana", 30.90, 75.86),
    "Rajasthan": ("Jaipur", 26.91, 75.79),
    "Sikkim": ("Gangtok", 27.33, 88.61),
    "Tamil Nadu": ("Chennai", 13.08, 80.27),
    "Telangana": ("Hyderabad", 17.39, 78.49),
    "Tripura": ("Agartala", 23.83, 91.29),
    "Uttar Pradesh": ("Lucknow", 26.85, 80.95),
    "Uttarakhand": ("Dehradun", 30.32, 78.03),
    "West Bengal": ("Kolkata", 22.57, 88.36),
    "Dadra and Nagar Haveli and Daman and Diu": ("Silvassa", 20.27, 73.02),
    "Andaman and Nicobar Islands": ("Port Blair", 11.62, 92.73),
}


def fetch(state: str, city: str, lat: float, lon: float) -> pd.DataFrame:
    cache = OUT / f"{state.replace(' ', '_')}.json"
    if not cache.exists():
        # Long date ranges count as many API "calls" on the free tier, so 429s are expected:
        # wait and retry instead of hammering the service.
        for attempt in range(40):
            r = requests.get(URL, params=dict(latitude=lat, longitude=lon, start_date=START, end_date=END,
                                              daily=DAILY, timezone="Asia/Kolkata"), timeout=120)
            if r.status_code != 429:
                break
            wait = 90 if attempt < 5 else 300
            print(f"  429 rate limit for {city}; waiting {wait}s (attempt {attempt + 1})", flush=True)
            time.sleep(wait)
        r.raise_for_status()
        cache.write_text(r.text, encoding="utf-8")
        time.sleep(20)  # spread requests out on the free tier
    d = json.loads(cache.read_text(encoding="utf-8"))["daily"]
    df = pd.DataFrame(d).rename(columns={"time": "date"})
    df.insert(0, "state", state)
    df.insert(1, "city", city)
    return df


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    frames = []
    for state, (city, lat, lon) in CITIES.items():
        df = fetch(state, city, lat, lon)
        print(f"{state:<45} {city:<20} {len(df):>6} days  max {df.temperature_2m_max.max():.1f} C")
        frames.append(df)
    allw = pd.concat(frames)
    allw.to_parquet(ROOT / "data" / "raw" / "weather_daily.parquet", index=False)
    print(f"\n{len(allw):,} rows for {allw.state.nunique()} states -> data/raw/weather_daily.parquet")


if __name__ == "__main__":
    main()
