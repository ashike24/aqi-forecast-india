"""Zero-shot foundation models. They see only the PM2.5 history of one city."""
import numpy as np
import pandas as pd
import torch

from .baselines import as_forecast
from .config import HORIZON, QUANTILES

CHRONOS_IDS = {
    "chronos_bolt_small": "amazon/chronos-bolt-small",
    "chronos_bolt_base": "amazon/chronos-bolt-base",
}
# 2.5 rather than 3.0: the 3.0 weights are licensed for non-production use only,
# which would rule them out for a live dashboard.
TIMESFM_ID = "google/timesfm-2.5-200m-pytorch"


class Chronos:
    def __init__(self, name: str):
        from chronos import BaseChronosPipeline

        device = "cuda" if torch.cuda.is_available() else "cpu"
        self.pipeline = BaseChronosPipeline.from_pretrained(
            CHRONOS_IDS[name], device_map=device, torch_dtype=torch.float32)

    def predict(self, series: list[np.ndarray]) -> list[pd.DataFrame]:
        contexts = [torch.tensor(s, dtype=torch.float32) for s in series]
        quantiles, _ = self.pipeline.predict_quantiles(
            contexts, prediction_length=HORIZON, quantile_levels=list(QUANTILES))
        quantiles = quantiles.float().cpu().numpy()
        return [as_forecast(q[:, 1], q) for q in quantiles]


class TimesFM:
    def __init__(self):
        import timesfm

        torch.set_float32_matmul_precision("high")
        self.model = timesfm.TimesFM_2p5_200M_torch.from_pretrained(TIMESFM_ID)
        self.model.compile(timesfm.ForecastConfig(
            max_context=2048, max_horizon=128, normalize_inputs=True,
            use_continuous_quantile_head=True, infer_is_positive=True,
            fix_quantile_crossing=True))

    def predict(self, series: list[np.ndarray]) -> list[pd.DataFrame]:
        point, quantiles = self.model.forecast(
            horizon=HORIZON, inputs=[s.astype(np.float32) for s in series])
        # Channel 0 is the mean; channels 1-9 are the deciles 0.1-0.9.
        return [as_forecast(p, q[:, [1, 5, 9]]) for p, q in zip(point, quantiles)]


def load(name: str):
    return TimesFM() if name == "timesfm_2p5" else Chronos(name)
