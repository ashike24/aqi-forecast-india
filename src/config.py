"""Shared constants."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
DAILY_CSV = DATA / "daily.csv"
BACKTEST_DIR = DATA / "backtest"
FIGURES = ROOT / "figures"
DOCS = ROOT / "docs"

TIMEZONE = "Asia/Kolkata"
CITIES = {"Delhi": (28.61, 77.21), "Kanpur": (26.45, 80.33)}

HORIZON = 7
QUANTILES = (0.1, 0.5, 0.9)
WEATHER = ["temperature", "humidity", "wind_speed", "precipitation"]
