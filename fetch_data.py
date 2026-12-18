"""Refresh DATA/raw.csv from the public USGS earthquake feed."""

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
RAW_FILE = ROOT / "DATA" / "raw.csv"
URL = "https://earthquake.usgs.gov/fdsnws/event/1/query"


class EarthquakeDataFetcher:
    """Fetch, flatten and save recent earthquake observations from USGS."""

    def __init__(self, url: str = URL):
        self.url = url

    def fetch(self, start_date: date | None = None, end_date: date | None = None) -> pd.DataFrame:
        end = end_date or date.today()
        start = start_date or end - timedelta(days=30)
        response = requests.get(
            self.url,
            params={"format": "geojson", "starttime": start.isoformat(),
                    "endtime": end.isoformat(), "orderby": "time", "limit": 20000},
            timeout=30,
        )
        response.raise_for_status()
        payload = response.json()
        features = payload.get("features")
        if not isinstance(features, list):
            raise ValueError("USGS response did not contain an earthquake feature list.")
        rows = []
        for feature in features:
            properties = feature.get("properties") or {}
            rows.append({
                "time": pd.to_datetime(properties.get("time"), unit="ms", utc=True, errors="coerce"),
                "place": properties.get("place"),
                "mag": properties.get("mag"),
                "mag_type": properties.get("magType"),
                "depth_km": (feature.get("geometry", {}).get("coordinates") or [None, None, None])[2],
                "significance": properties.get("sig"),
                "tsunami": properties.get("tsunami", 0),
            })
        frame = pd.DataFrame(rows)
        if frame.empty:
            raise ValueError("USGS returned no earthquake records for that date range.")
        frame = frame.dropna(subset=["time", "place", "mag", "depth_km"])
        return frame.sort_values("time", ascending=False).reset_index(drop=True)

    def save(self, frame: pd.DataFrame, path: str | Path = RAW_FILE) -> Path:
        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        frame.to_csv(destination, index=False)
        return destination


if __name__ == "__main__":
    data = EarthquakeDataFetcher().fetch()
    saved_path = EarthquakeDataFetcher().save(data)
    print(f"Saved {len(data)} earthquake records to {saved_path}")
