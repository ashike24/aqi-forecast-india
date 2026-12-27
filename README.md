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

## Results

The tables are copied from [data/results.md](data/results.md). The full numbers are in
[data/results.json](data/results.json) and every forecast is in `data/backtest/`.
MAE, RMSE and CRPS are in µg/m³, and lower is better.

### Both cities, all horizons

| Model | MAE | RMSE | MASE | CRPS | 80% coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 21.47 | 30.02 | 0.895 | 13.69 | 75.5% |
| LightGBM | 22.37 | 31.21 | 0.928 | 14.79 | 64.6% |
| Chronos-Bolt base | 22.34 | 31.50 | 0.934 | 14.16 | 76.6% |
| Chronos-Bolt small | 22.57 | 31.54 | 0.944 | 14.30 | 76.2% |
| Climatology | 23.86 | 33.49 | 0.985 | 16.59 | 66.8% |
| Persistence | 26.76 | 38.02 | 1.123 | 18.31 | 72.4% |
| Seasonal naive | 30.76 | 42.91 | 1.281 | 21.33 | 74.7% |

### Delhi, all horizons

| Model | MAE | RMSE | MASE | CRPS | 80% coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 24.03 | 33.50 | 0.873 | 15.35 | 78.3% |
| Chronos-Bolt base | 24.52 | 34.97 | 0.890 | 15.63 | 81.3% |
| Chronos-Bolt small | 24.74 | 34.91 | 0.898 | 15.68 | 80.2% |
| LightGBM | 25.80 | 35.20 | 0.937 | 16.96 | 64.6% |
| Persistence | 28.60 | 41.71 | 1.038 | 20.02 | 76.9% |
| Climatology | 28.55 | 38.86 | 1.039 | 20.12 | 66.2% |
| Seasonal naive | 34.53 | 47.21 | 1.254 | 24.15 | 73.6% |

### Kanpur, all horizons

| Model | MAE | RMSE | MASE | CRPS | 80% coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 18.91 | 26.07 | 0.917 | 12.03 | 72.8% |
| LightGBM | 18.95 | 26.62 | 0.919 | 12.62 | 64.6% |
| Climatology | 19.18 | 27.07 | 0.931 | 13.07 | 67.3% |
| Chronos-Bolt base | 20.17 | 27.61 | 0.978 | 12.68 | 72.0% |
| Chronos-Bolt small | 20.40 | 27.75 | 0.989 | 12.92 | 72.3% |
| Persistence | 24.92 | 33.93 | 1.208 | 16.61 | 67.9% |
| Seasonal naive | 26.99 | 38.13 | 1.308 | 18.51 | 75.8% |

### Delhi, MAE by horizon (days)

| Model | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 15.29 | 23.48 | 25.67 | 24.39 | 26.43 | 25.02 | 27.95 |
| LightGBM | 20.43 | 25.18 | 27.03 | 26.77 | 27.14 | 26.11 | 27.90 |
| Chronos-Bolt base | 15.12 | 21.98 | 24.27 | 26.87 | 28.85 | 26.43 | 28.10 |
| Chronos-Bolt small | 14.95 | 22.60 | 24.74 | 27.21 | 29.01 | 26.43 | 28.26 |
| Climatology | 31.63 | 29.14 | 29.23 | 25.22 | 26.44 | 27.03 | 31.18 |
| Persistence | 15.15 | 23.85 | 28.70 | 32.95 | 33.52 | 31.85 | 34.20 |
| Seasonal naive | 38.10 | 34.01 | 34.79 | 34.58 | 34.90 | 31.13 | 34.20 |

### Kanpur, MAE by horizon (days)

| Model | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 13.20 | 19.22 | 20.33 | 19.45 | 20.09 | 18.16 | 21.91 |
| LightGBM | 14.44 | 16.50 | 18.96 | 18.76 | 20.13 | 19.56 | 24.29 |
| Chronos-Bolt base | 13.79 | 20.13 | 20.89 | 20.56 | 21.39 | 20.19 | 24.21 |
| Chronos-Bolt small | 14.50 | 20.30 | 21.32 | 20.60 | 21.02 | 20.87 | 24.24 |
| Climatology | 20.49 | 18.71 | 20.22 | 18.21 | 18.33 | 16.25 | 22.03 |
| Persistence | 14.86 | 23.12 | 24.80 | 23.94 | 26.77 | 28.60 | 32.37 |
| Seasonal naive | 28.59 | 25.50 | 26.45 | 26.70 | 26.74 | 22.61 | 32.37 |

### Diebold-Mariano tests

Absolute-error loss, Harvey-Leybourne-Newbold correction, two-sided p-values from t(n-1), n = 52 origins. A negative statistic means the first model has the lower error. "Both" averages the two cities' losses at each origin. P-values are not adjusted for multiple comparisons. At horizon 7, persistence and seasonal naive copy the same day, so they are identical.

#### Horizon 1

| Comparison | Delhi | Kanpur | Both |
| --- | ---: | ---: | ---: |
| Persistence vs Seasonal naive | -4.92 (p<0.001) | -3.92 (p<0.001) | -5.51 (p<0.001) |
| Climatology vs Seasonal naive | -1.40 (p=0.167) | -2.43 (p=0.019) | -2.04 (p=0.047) |
| LightGBM vs Seasonal naive | -3.94 (p<0.001) | -4.26 (p<0.001) | -4.70 (p<0.001) |
| Chronos-Bolt small vs Seasonal naive | -5.20 (p<0.001) | -4.11 (p<0.001) | -5.74 (p<0.001) |
| Chronos-Bolt base vs Seasonal naive | -5.00 (p<0.001) | -4.26 (p<0.001) | -5.65 (p<0.001) |
| TimesFM 2.5 vs Seasonal naive | -5.03 (p<0.001) | -4.34 (p<0.001) | -5.65 (p<0.001) |
| Chronos-Bolt small vs LightGBM | -2.43 (p=0.019) | 0.04 (p=0.970) | -1.69 (p=0.098) |
| Chronos-Bolt base vs LightGBM | -2.32 (p=0.024) | -0.38 (p=0.707) | -1.77 (p=0.083) |

#### Horizon 7

| Comparison | Delhi | Kanpur | Both |
| --- | ---: | ---: | ---: |
| Persistence vs Seasonal naive | identical | identical | identical |
| Climatology vs Seasonal naive | -0.63 (p=0.530) | -3.12 (p=0.003) | -2.00 (p=0.051) |
| LightGBM vs Seasonal naive | -1.55 (p=0.127) | -3.14 (p=0.003) | -2.53 (p=0.014) |
| Chronos-Bolt small vs Seasonal naive | -1.84 (p=0.072) | -3.70 (p<0.001) | -3.13 (p=0.003) |
| Chronos-Bolt base vs Seasonal naive | -1.88 (p=0.066) | -3.76 (p<0.001) | -3.10 (p=0.003) |
| TimesFM 2.5 vs Seasonal naive | -1.64 (p=0.107) | -3.64 (p<0.001) | -2.89 (p=0.006) |
| Chronos-Bolt small vs LightGBM | 0.21 (p=0.835) | -0.04 (p=0.970) | 0.11 (p=0.913) |
| Chronos-Bolt base vs LightGBM | 0.12 (p=0.907) | -0.06 (p=0.954) | 0.04 (p=0.965) |

### Figures

![Mean absolute error by forecast horizon for Delhi and Kanpur](figures/mae_by_horizon.png)

![Example seven-day TimesFM forecasts with 80% intervals](figures/fan_charts.png)

The example origins sit at fixed positions in the test year and were not picked by
how well the forecast did.

## Findings

1. **TimesFM 2.5 was the most accurate overall, by a small margin.** Its MASE was
   0.895, against 0.928 for LightGBM and 0.934 for Chronos-Bolt base. TimesFM was
   tested only against seasonal naive, so its lead over LightGBM is not shown to be
   statistically significant.
2. **One day ahead in Delhi, the foundation models barely improved on persistence.**
   MAE was 15.29 for TimesFM, 14.95 for Chronos-Bolt small and 15.15 for persistence.
   They pull ahead of persistence from day 3 onwards.
3. **Chronos-Bolt and LightGBM were hard to separate.** Chronos-Bolt base was better
   for Delhi one day ahead (15.12 against 20.43, p=0.024). There was no significant
   difference for Kanpur, or for either city at 7 days. With this many tests, one
   p-value of that size is weak evidence.
4. **Climatology is a strong baseline for Kanpur.** It had the lowest MAE of any model
   at days 4 to 6, and its overall MAE of 19.18 was close to TimesFM's 18.91.
5. **Most intervals were too narrow.** Nominal 80% intervals covered 75.5% of outcomes
   for TimesFM and only 64.6% for LightGBM. Chronos-Bolt was close to 80% in Delhi but
   covered about 72% in Kanpur.

## Limitations

- PM2.5 comes from the CAMS model rather than ground stations.
- Only two cities are covered, and both are on the Indo-Gangetic Plain.
- The backtest covers 12 months, so each season appears once.
- With weekly origins there are 52 forecasts per city at each horizon, which limits
  what the tests can detect. All origins fall on the same weekday, so each horizon
  always lands on the same day of the week.
- The dashboard model was chosen on the same backtest that is reported here, so its
  scores may be slightly optimistic.
- LightGBM was not tuned and does not use weather forecasts, which could help it.

## Next steps

- Use ground-station data, for example from CPCB monitors, as the target.
- Add more cities.
- Fine-tune Chronos on Indian air-quality series, and try the newer Chronos-3.
- Feed archived weather forecasts to the models that accept covariates.
- Calibrate the intervals, for example with conformal prediction.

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
