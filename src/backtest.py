"""Rolling-origin backtest: weekly origins over the last 12 months, horizons 1-7.

An origin is the last day a model may see. Every model receives the table cut at
the origin, so nothing later can leak in. Forecasts are appended to
data/backtest/<model>.csv as they finish; a rerun computes only what is missing.

    python -m src.backtest                          # everything
    python -m src.backtest --models lightgbm        # one group, can run alongside others
"""
import argparse
import os
from concurrent.futures import ProcessPoolExecutor, as_completed

import numpy as np
import pandas as pd

from .config import BACKTEST_DIR, CITIES, HORIZON
from .data import city_frame, load_daily
from .models import ALL_MODELS, BASELINES, FOUNDATION, GBM

N_ORIGINS = 52
STEP = 7
GPU_BATCH = 13  # origins per foundation-model batch
KEYS = ["origin", "city", "h"]


def origins_for(end: pd.Timestamp) -> list[pd.Timestamp]:
    """Weekly origins; the last one leaves exactly HORIZON observed days after it."""
    last = end - pd.Timedelta(days=HORIZON)
    return [last - pd.Timedelta(days=STEP * i) for i in range(N_ORIGINS)][::-1]


def cut(full: dict[str, pd.DataFrame], origin: pd.Timestamp) -> dict[str, pd.DataFrame]:
    return {city: frame.loc[:origin] for city, frame in full.items()}


def score_rows(forecast: pd.DataFrame, full: pd.DataFrame, origin: pd.Timestamp, city: str) -> pd.DataFrame:
    """Attach the outcomes and the MASE scale (in-sample seasonal-naive MAE)."""
    y = full["pm25"]
    past = y.loc[:origin].to_numpy()
    dates = [origin + pd.Timedelta(days=int(h)) for h in forecast["h"]]
    return forecast.assign(
        origin=origin, city=city, date=dates, y=y.reindex(dates).to_numpy(),
        scale=np.abs(past[7:] - past[:-7]).mean())


def done_origins(model: str) -> set:
    path = BACKTEST_DIR / f"{model}.csv"
    if not path.exists():
        return set()
    counts = pd.read_csv(path, parse_dates=["origin"]).groupby("origin").size()
    return set(counts[counts >= HORIZON * len(CITIES)].index)


def append(model: str, rows: list[pd.DataFrame]) -> None:
    path = BACKTEST_DIR / f"{model}.csv"
    columns = [*KEYS, "date", "y", "point", "q10", "q50", "q90", "scale"]
    table = pd.concat(rows)[columns]
    table.round(dict.fromkeys(columns[4:], 4)).to_csv(
        path, mode="a", header=not path.exists(), index=False, lineterminator="\n")


def gbm_origin(full: dict, origin: pd.Timestamp) -> list[pd.DataFrame]:
    from . import gbm

    histories = cut(full, origin)
    models = gbm.fit(histories)
    return [score_rows(gbm.predict(models, h, c), full[c], origin, c) for c, h in histories.items()]


def run_model(model: str, full: dict, origins: list, workers: int) -> None:
    done = done_origins(model)
    todo = [o for o in origins if o not in done]
    print(f"{model}: {len(todo)} of {len(origins)} origins to run", flush=True)
    if not todo:
        return
    if model in BASELINES:
        for origin in todo:
            append(model, [score_rows(BASELINES[model](h), full[c], origin, c)
                           for c, h in cut(full, origin).items()])
    elif model == GBM:
        with ProcessPoolExecutor(workers) as pool:
            futures = {pool.submit(gbm_origin, full, o): o for o in todo}
            for i, future in enumerate(as_completed(futures), 1):
                append(model, future.result())
                print(f"  {model} {i}/{len(todo)}", flush=True)
    else:
        from . import foundation

        loaded = foundation.load(model)
        for i in range(0, len(todo), GPU_BATCH):
            jobs = [(o, c, h) for o in todo[i:i + GPU_BATCH] for c, h in cut(full, o).items()]
            forecasts = loaded.predict([h["pm25"].to_numpy() for _, _, h in jobs])
            append(model, [score_rows(f, full[c], o, c) for f, (o, c, _) in zip(forecasts, jobs)])
            print(f"  {model} {min(i + GPU_BATCH, len(todo))}/{len(todo)}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--models", nargs="+", default=ALL_MODELS, choices=ALL_MODELS)
    parser.add_argument("--end", help="last observed day to use (default: last day in daily.csv)")
    parser.add_argument("--workers", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 3)))
    args = parser.parse_args()

    daily = load_daily()
    end = pd.Timestamp(args.end) if args.end else daily.groupby("city")["date"].max().min()
    full = {city: city_frame(daily, city).loc[:end] for city in CITIES}
    origins = origins_for(end)
    print(f"Origins {origins[0].date()} to {origins[-1].date()}, data to {end.date()}")
    BACKTEST_DIR.mkdir(parents=True, exist_ok=True)

    failed = []
    for model in args.models:
        try:
            run_model(model, full, origins, args.workers)
        except Exception as exc:
            if model not in FOUNDATION:
                raise
            failed.append(model)
            print(f"{model} failed: {type(exc).__name__}: {exc}", flush=True)
    if failed:
        raise SystemExit(f"Failed models: {', '.join(failed)}")


if __name__ == "__main__":
    main()
