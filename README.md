# aqi-forecast-india

Daily PM2.5 forecasts for Delhi and Kanpur, 1 to 7 days ahead. The project asks
whether zero-shot time-series foundation models, used without any training on
this data, beat classical baselines and a trained LightGBM model.

**[Live dashboard](https://ashike24.github.io/aqi-forecast-india/)**: the last 60
days and the next 7 days for each city, refreshed every morning by GitHub Actions.

**Short answer:** TimesFM 2.5 had the lowest average error over a 12-month
backtest, but its lead over LightGBM is small. All three foundation models clearly
beat the seasonal naive forecast one day ahead. For Delhi one day ahead, simply
repeating yesterday's value was about as accurate.

## Data

`data/daily.csv` holds daily means from August 2022 for Delhi (28.61, 77.21) and
Kanpur (26.45, 80.33):

- hourly PM2.5 and PM10 from the [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api)
- daily temperature, humidity, wind speed and precipitation from the
  [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)

**The PM values are CAMS atmospheric-model estimates for a grid cell, not
ground-station measurements.** Every error below is measured against CAMS, so this
project shows how well the models predict CAMS, not what a monitor would read.

One 36-hour outage in December 2022 is treated as missing. See
[data/README.md](data/README.md) for the columns and the cleaning rule.

## Models

| Model | What it does |
| --- | --- |
| Seasonal naive | Value 7 days before the target day |
| Persistence | Last observed value |
| Climatology | Mean of earlier years' values within 7 days of the target day of year |
| LightGBM | One model for both cities and all horizons, using lags, rolling means, calendar and past weather; separate models for the point forecast and the 0.1, 0.5 and 0.9 quantiles |
| Chronos-Bolt small, base | Zero-shot, from `amazon/chronos-bolt-small` and `amazon/chronos-bolt-base` |
| TimesFM 2.5 | Zero-shot, from `google/timesfm-2.5-200m-pytorch` |

- The foundation models see only the PM2.5 history of one city.
- LightGBM uses weather only up to the origin. Weather on the target day would not
  be known when forecasting, so using it would be leakage.
- Seasonal naive and persistence get their intervals from their own errors over the
  previous 90 days. Climatology uses the spread of its sample.
- LightGBM's settings were fixed in advance and not tuned.
- TimesFM installed and ran on Windows without trouble. Version 2.5 is used because
  the newer 3.0 weights are licensed for non-production use only.

## Backtest

- There are 52 weekly origins covering the most recent 12 months, with horizons of
  1 to 7 days, so each day in the period is forecast once per city and model.
- Every model receives the table cut at the origin. LightGBM is retrained at every
  origin.
- The test year starts after the public releases of Chronos-Bolt (November 2024) and
  TimesFM 2.5 (September 2025), so neither can have seen it in pretraining.
- **MASE** divides the error by the in-sample seasonal-naive error before each origin.
- **CRPS** is approximated from the 0.1, 0.5 and 0.9 quantiles for every model.
- **Diebold-Mariano tests** use absolute error and the Harvey-Leybourne-Newbold
  correction. Origins are 7 days apart, so forecasts from different origins do not
  overlap at these horizons.

## Run it

Needs Windows PowerShell and Python 3.12. No API key is required.

```powershell
.\run.ps1 setup       # create .venv and install (add -Cuda for the GPU build of torch)
.\run.ps1 data        # rebuild data/daily.csv
.\run.ps1 backtest    # run the backtest; a rerun continues where it stopped
.\run.ps1 report      # write data/results.md, data/results.json and figures/
.\run.ps1 dashboard   # write docs/index.html
.\run.ps1             # all of the above
```

The published results were run on a CPU, where the backtest takes a few minutes.
The daily refresh adds new days to `data/daily.csv`, and the backtest uses the latest
12 months by default. To repeat the published period, run
`.venv\Scripts\python -m src.backtest --end 2026-12-26`.

| Path | Contents |
| --- | --- |
| `src/data.py` | Download and daily aggregation |
| `src/baselines.py`, `src/gbm.py`, `src/foundation.py` | The models |
| `src/backtest.py`, `src/report.py` | Rolling-origin forecasts, then metrics, tests and figures |
| `src/dashboard.py` | Builds the dashboard page |
| `.github/workflows/refresh.yml` | Daily refresh on CPU |

## License

MIT. Data from [Open-Meteo](https://open-meteo.com/) (CC BY 4.0), containing
Copernicus Atmosphere Monitoring Service information.
