"""LightGBM on lag, rolling, calendar and weather features.

One pooled model covers both cities and all horizons, with the horizon as a
feature. All PM2.5 inputs and the target are log1p-transformed. Weather enters
only as values already observed on the origin day or earlier: realised weather on
the target day would not be known when forecasting.
"""
import lightgbm as lgb
import numpy as np
import pandas as pd

from .baselines import as_forecast
from .config import CITIES, HORIZON, QUANTILES, WEATHER

LAGS = [0, 1, 2, 3, 4, 5, 6, 7, 13, 20, 27]
WINDOWS = [3, 7, 14, 28]
PARAMS = dict(
    n_estimators=300, learning_rate=0.03, num_leaves=15, min_child_samples=40,
    subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=0, verbose=-1,
)


def origin_features(history: pd.DataFrame) -> pd.DataFrame:
    """Features known at the end of each day; every window looks backwards."""
    y = np.log1p(history["pm25"])
    pm10 = np.log1p(history["pm10"])
    cols = {f"lag_{k}": y.shift(k) for k in LAGS}
    for w in WINDOWS:
        cols[f"mean_{w}"] = y.rolling(w).mean()
    cols["std_7"] = y.rolling(7).std()
    cols["std_28"] = y.rolling(28).std()
    cols["pm10_0"] = pm10
    cols["pm10_mean_7"] = pm10.rolling(7).mean()
    for name in WEATHER:
        cols[f"{name}_0"] = history[name]
        cols[f"{name}_mean_3"] = history[name].rolling(3).mean()
        cols[f"{name}_mean_7"] = history[name].rolling(7).mean()
    return pd.DataFrame(cols)


def add_target_features(features: pd.DataFrame, h: int, city: str) -> pd.DataFrame:
    target = features.index + pd.Timedelta(days=h)
    angle = 2 * np.pi * target.dayofyear.to_numpy() / 365.25
    return features.assign(
        h=h, city=list(CITIES).index(city), weekday=target.dayofweek,
        doy_sin=np.sin(angle), doy_cos=np.cos(angle),
    )


def fit(histories: dict[str, pd.DataFrame], n_jobs: int = 2) -> dict:
    """Train the point model and one model per quantile on data up to the origin."""
    xs, ys = [], []
    for city, history in histories.items():
        features = origin_features(history)
        for h in range(1, HORIZON + 1):
            target = np.log1p(history["pm25"]).shift(-h)
            keep = features.notna().all(axis=1) & target.notna()
            xs.append(add_target_features(features[keep], h, city))
            ys.append(target[keep])
    x, y = pd.concat(xs), pd.concat(ys)
    models = {"point": lgb.LGBMRegressor(objective="l2", n_jobs=n_jobs, **PARAMS).fit(x, y)}
    for q in QUANTILES:
        models[q] = lgb.LGBMRegressor(objective="quantile", alpha=q, n_jobs=n_jobs, **PARAMS).fit(x, y)
    return models


def predict(models: dict, history: pd.DataFrame, city: str) -> pd.DataFrame:
    last = origin_features(history.tail(60)).tail(1)
    x = pd.concat([add_target_features(last, h, city) for h in range(1, HORIZON + 1)])
    out = {k: np.expm1(m.predict(x)) for k, m in models.items()}
    return as_forecast(out["point"], np.column_stack([out[q] for q in QUANTILES]))
