"""Download PM2.5/PM10 and weather from Open-Meteo and build data/daily.csv.

PM values are CAMS atmospheric-model estimates served by Open-Meteo, not
ground-station measurements. Days are calendar days in India Standard Time.
"""
import time
from datetime import timedelta

import pandas as pd
import requests

from .config import CITIES, DAILY_CSV, DATA, TIMEZONE, WEATHER

AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
SEARCH_START = "2022-07-01"  # before the first hour the API has for these cities
WEATHER_FIELDS = {
    "temperature_2m_mean": "temperature",
    "relative_humidity_2m_mean": "humidity",
    "wind_speed_10m_mean": "wind_speed",
    "precipitation_sum": "precipitation",
}
MIN_HOURS = 16  # a daily mean needs at least this many hourly values
# The archive has a 36-hour outage (13-16 Dec 2022) in both cities where PM2.5 drops
# to below 1 and then jumps back. No other hour is below this limit.
MIN_VALID_PM25 = 2.0


def get_json(url: str, params: dict, attempts: int = 5) -> dict:
    for attempt in range(attempts):
        try:
            response = requests.get(url, params=params, timeout=90)
            if response.ok:
                return response.json()
            error = f"{response.status_code}: {response.text[:200]}"
        except requests.RequestException as exc:
            error = str(exc)
        if attempt < attempts - 1:
            time.sleep(5 * 2**attempt)
    raise RuntimeError(f"{url} failed after {attempts} attempts: {error}")


def yesterday() -> str:
    today = pd.Timestamp.now(tz=TIMEZONE).normalize()
    return (today - timedelta(days=1)).strftime("%Y-%m-%d")


def fetch_air(lat: float, lon: float, end: str) -> pd.DataFrame:
    hourly = get_json(AIR_URL, {
        "latitude": lat, "longitude": lon, "hourly": "pm2_5,pm10",
        "start_date": SEARCH_START, "end_date": end, "timezone": TIMEZONE,
    })["hourly"]
    frame = pd.DataFrame(hourly)
    frame["date"] = pd.to_datetime(frame.pop("time")).dt.normalize()
    frame.loc[frame["pm2_5"] < MIN_VALID_PM25, ["pm2_5", "pm10"]] = float("nan")
    grouped = frame.groupby("date")[["pm2_5", "pm10"]]
    daily = grouped.mean().where(grouped.count() >= MIN_HOURS)
    return daily.rename(columns={"pm2_5": "pm25"})


def fetch_weather(lat: float, lon: float, start: str, end: str) -> pd.DataFrame:
    daily = get_json(WEATHER_URL, {
        "latitude": lat, "longitude": lon, "daily": ",".join(WEATHER_FIELDS),
        "start_date": start, "end_date": end, "timezone": TIMEZONE,
    })["daily"]
    frame = pd.DataFrame(daily).rename(columns=WEATHER_FIELDS)
    frame["date"] = pd.to_datetime(frame.pop("time"))
    return frame.set_index("date")


def build() -> pd.DataFrame:
    end = yesterday()
    parts = []
    for city, (lat, lon) in CITIES.items():
        air = fetch_air(lat, lon, end)
        air = air.loc[air["pm25"].first_valid_index():air["pm25"].last_valid_index()]
        start, last = (d.strftime("%Y-%m-%d") for d in (air.index[0], air.index[-1]))
        table = air.join(fetch_weather(lat, lon, start, last))
        # Short gaps only; filling forward never uses a later value.
        gaps = int(table.isna().any(axis=1).sum())
        table = table.asfreq("D").ffill(limit=3)
        if table["pm25"].isna().any():
            raise RuntimeError(f"{city}: PM2.5 gap longer than 3 days")
        table.insert(0, "city", city)
        parts.append(table)
        print(f"{city}: {len(table)} days, {start} to {last}, {gaps} rows with gaps filled")
    return pd.concat(parts).reset_index()


def load_daily() -> pd.DataFrame:
    return pd.read_csv(DAILY_CSV, parse_dates=["date"])


def city_frame(daily: pd.DataFrame, city: str) -> pd.DataFrame:
    return daily[daily["city"] == city].set_index("date").sort_index().drop(columns="city")


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    table = build()
    table.round(dict.fromkeys(["pm25", "pm10", *WEATHER], 2)).to_csv(DAILY_CSV, index=False, lineterminator="\n")
    print(f"Wrote {len(table)} rows to {DAILY_CSV}")
