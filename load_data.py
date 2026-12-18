"""Load and clean the USGS earthquake CSV used by the dashboard."""

from pathlib import Path

import pandas as pd

DATA_FILE = Path(__file__).resolve().parent / "DATA" / "raw.csv"
REQUIRED_COLUMNS = ("time", "place", "mag", "depth_km")


class EarthquakeData:
    """Owns the path and loading/cleaning steps for earthquake observations."""

    def __init__(self, path: str | Path = DATA_FILE):
        self.path = Path(path)

    def load(self) -> pd.DataFrame:
        """Read a local CSV and return validated, clean observations."""
        if not self.path.exists():
            raise FileNotFoundError(f"Earthquake data file not found: {self.path}")
        frame = pd.read_csv(self.path)
        missing = set(REQUIRED_COLUMNS) - set(frame.columns)
        if missing:
            raise ValueError("CSV is missing required columns: " + ", ".join(sorted(missing)))
        frame = frame.copy()
        frame["time"] = pd.to_datetime(frame["time"], errors="coerce", utc=True)
        frame["mag"] = pd.to_numeric(frame["mag"], errors="coerce")
        frame["depth_km"] = pd.to_numeric(frame["depth_km"], errors="coerce")
        frame["place"] = frame["place"].fillna("").astype(str).str.strip()
        frame = frame.dropna(subset=["time", "mag", "depth_km"])
        frame = frame[frame["place"].ne("")]
        if "tsunami" in frame.columns:
            frame["tsunami"] = pd.to_numeric(frame["tsunami"], errors="coerce").fillna(0).astype(int)
        else:
            frame["tsunami"] = 0
        return frame.sort_values("time", ascending=False).reset_index(drop=True)
