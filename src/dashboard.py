"""Forecast the next seven days with the best backtested model and write docs/index.html."""
import json
from pathlib import Path

import pandas as pd

from .config import CITIES, DATA, DOCS, HORIZON, TIMEZONE
from .data import city_frame, load_daily
from .models import LABELS, forecast_now

HISTORY_DAYS = 60
TEMPLATE = Path(__file__).with_name("dashboard_template.html")


def dates(index) -> list[str]:
    return [d.strftime("%Y-%m-%d") for d in index]


def main() -> None:
    results = json.loads((DATA / "results.json").read_text(encoding="utf-8"))
    model = results["best_model"]
    scores = {r["city"]: r for r in results["by_city"] if r["model"] == model}
    daily = load_daily()
    data_to = daily.groupby("city")["date"].max().min()
    histories = {city: city_frame(daily, city).loc[:data_to] for city in CITIES}
    forecasts = forecast_now(model, histories)

    cities = []
    for city, history in histories.items():
        recent = history["pm25"].tail(HISTORY_DAYS)
        forecast = forecasts[city].round(2)
        ahead = pd.date_range(data_to + pd.Timedelta(days=1), periods=HORIZON)
        cities.append({
            "name": city, "mae": scores[city]["MAE"], "coverage": scores[city]["coverage80"],
            "history": {"date": dates(recent.index), "pm25": recent.round(2).tolist()},
            "forecast": {"date": dates(ahead), **{c: forecast[c].tolist() for c in ("point", "q10", "q90")}},
        })
    payload = {
        "generated": pd.Timestamp.now(tz=TIMEZONE).strftime("%Y-%m-%d %H:%M"),
        "data_to": f"{data_to:%Y-%m-%d}", "model": LABELS[model], "horizon": HORIZON,
        "history_days": HISTORY_DAYS, "cities": cities,
        "backtest": {k: results[k] for k in ("n_origins", "first_origin", "last_origin")},
    }
    DOCS.mkdir(exist_ok=True)
    (DOCS / ".nojekyll").touch()
    html = TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/", json.dumps(payload))
    (DOCS / "index.html").write_text(html, encoding="utf-8", newline="\n")
    print(f"Wrote docs/index.html with {LABELS[model]}, data to {payload['data_to']}")


if __name__ == "__main__":
    main()
