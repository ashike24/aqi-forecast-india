"""Classical baselines.

Every forecaster takes the daily history up to and including the origin day and
returns a DataFrame with one row per horizon and columns h, point, q10, q50, q90.
"""
import numpy as np
import pandas as pd

from .config import HORIZON, QUANTILES

SEASON = 7
ERROR_WINDOW = 90  # days of past forecast errors behind the baseline intervals
CLIM_HALF_WINDOW = 7  # days either side of the target day of year


def as_forecast(point, quantiles) -> pd.DataFrame:
    """quantiles: array of shape (HORIZON, 3). Concentrations cannot be negative."""
    quantiles = np.sort(np.clip(np.asarray(quantiles, float), 0, None), axis=1)
    out = pd.DataFrame(quantiles, columns=["q10", "q50", "q90"])
    out.insert(0, "point", np.clip(np.asarray(point, float), 0, None))
    out.insert(0, "h", np.arange(1, HORIZON + 1))
    return out


def with_past_errors(y: np.ndarray, point: np.ndarray, lags: list[int]) -> pd.DataFrame:
    """Add quantiles of the errors the same rule made over the last ERROR_WINDOW days.

    lags[h-1] is how many days before the target the value being copied lies.
    """
    rows = []
    for value, lag in zip(point, lags):
        errors = (y[lag:] - y[:-lag])[-ERROR_WINDOW:]
        rows.append(value + np.quantile(errors, QUANTILES))
    return as_forecast(point, rows)


def seasonal_naive(history: pd.DataFrame) -> pd.DataFrame:
    """The value on the same weekday of the last observed week."""
    y = history["pm25"].to_numpy()
    return with_past_errors(y, y[-SEASON:][:HORIZON], [SEASON] * HORIZON)


def persistence(history: pd.DataFrame) -> pd.DataFrame:
    """The last observed value at every horizon."""
    y = history["pm25"].to_numpy()
    return with_past_errors(y, np.repeat(y[-1], HORIZON), list(range(1, HORIZON + 1)))


def climatology(history: pd.DataFrame) -> pd.DataFrame:
    """Mean of past values within a week of the target day of year."""
    y = history["pm25"].to_numpy()
    doy = history.index.dayofyear.to_numpy()
    points, quantiles = [], []
    for h in range(1, HORIZON + 1):
        target = (history.index[-1] + pd.Timedelta(days=h)).dayofyear
        gap = np.abs(doy - target)
        # Leave out the current season: only values from earlier years count.
        old = np.arange(len(y))[::-1] + h > 180
        sample = y[(np.minimum(gap, 365 - gap) <= CLIM_HALF_WINDOW) & old]
        points.append(sample.mean())
        quantiles.append(np.quantile(sample, QUANTILES))
    return as_forecast(points, quantiles)
