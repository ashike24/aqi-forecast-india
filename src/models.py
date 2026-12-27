"""Model registry used by the backtest and the dashboard."""
from . import baselines

BASELINES = {
    "seasonal_naive": baselines.seasonal_naive,
    "persistence": baselines.persistence,
    "climatology": baselines.climatology,
}
GBM = "lightgbm"
FOUNDATION = ["chronos_bolt_small", "chronos_bolt_base", "timesfm_2p5"]
ALL_MODELS = [*BASELINES, GBM, *FOUNDATION]

LABELS = {
    "seasonal_naive": "Seasonal naive",
    "persistence": "Persistence",
    "climatology": "Climatology",
    "lightgbm": "LightGBM",
    "chronos_bolt_small": "Chronos-Bolt small",
    "chronos_bolt_base": "Chronos-Bolt base",
    "timesfm_2p5": "TimesFM 2.5",
}


def forecast_now(name: str, histories: dict) -> dict:
    """Forecast the next days for every city from the end of its history."""
    if name in BASELINES:
        return {c: BASELINES[name](h) for c, h in histories.items()}
    if name == GBM:
        from . import gbm
        models = gbm.fit(histories, n_jobs=-1)
        return {c: gbm.predict(models, h, c) for c, h in histories.items()}
    from . import foundation
    model = foundation.load(name)
    return dict(zip(histories, model.predict([h["pm25"].to_numpy() for h in histories.values()])))
