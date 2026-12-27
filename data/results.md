# Backtest results

52 weekly origins from 2025-12-27 to 2026-12-19, horizons 1-7 days, 728 forecasts per model. MAE, RMSE and CRPS are in µg/m³; lower is better.

MASE divides each error by the in-sample seasonal-naive MAE before that origin. CRPS is approximated as twice the mean pinball loss at the 0.1, 0.5 and 0.9 quantiles, the same grid for every model. Coverage should be close to 80%. Tables are sorted by MASE.

## Both cities, all horizons

| Model | MAE | RMSE | MASE | CRPS | 80% coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 21.47 | 30.02 | 0.895 | 13.69 | 75.5% |
| LightGBM | 22.37 | 31.21 | 0.928 | 14.79 | 64.6% |
| Chronos-Bolt base | 22.34 | 31.50 | 0.934 | 14.16 | 76.6% |
| Chronos-Bolt small | 22.57 | 31.54 | 0.944 | 14.30 | 76.2% |
| Climatology | 23.86 | 33.49 | 0.985 | 16.59 | 66.8% |
| Persistence | 26.76 | 38.02 | 1.123 | 18.31 | 72.4% |
| Seasonal naive | 30.76 | 42.91 | 1.281 | 21.33 | 74.7% |

## Delhi, all horizons

| Model | MAE | RMSE | MASE | CRPS | 80% coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 24.03 | 33.50 | 0.873 | 15.35 | 78.3% |
| Chronos-Bolt base | 24.52 | 34.97 | 0.890 | 15.63 | 81.3% |
| Chronos-Bolt small | 24.74 | 34.91 | 0.898 | 15.68 | 80.2% |
| LightGBM | 25.80 | 35.20 | 0.937 | 16.96 | 64.6% |
| Persistence | 28.60 | 41.71 | 1.038 | 20.02 | 76.9% |
| Climatology | 28.55 | 38.86 | 1.039 | 20.12 | 66.2% |
| Seasonal naive | 34.53 | 47.21 | 1.254 | 24.15 | 73.6% |

## Kanpur, all horizons

| Model | MAE | RMSE | MASE | CRPS | 80% coverage |
| --- | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 18.91 | 26.07 | 0.917 | 12.03 | 72.8% |
| LightGBM | 18.95 | 26.62 | 0.919 | 12.62 | 64.6% |
| Climatology | 19.18 | 27.07 | 0.931 | 13.07 | 67.3% |
| Chronos-Bolt base | 20.17 | 27.61 | 0.978 | 12.68 | 72.0% |
| Chronos-Bolt small | 20.40 | 27.75 | 0.989 | 12.92 | 72.3% |
| Persistence | 24.92 | 33.93 | 1.208 | 16.61 | 67.9% |
| Seasonal naive | 26.99 | 38.13 | 1.308 | 18.51 | 75.8% |

## Delhi, MAE by horizon (days)

| Model | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 15.29 | 23.48 | 25.67 | 24.39 | 26.43 | 25.02 | 27.95 |
| LightGBM | 20.43 | 25.18 | 27.03 | 26.77 | 27.14 | 26.11 | 27.90 |
| Chronos-Bolt base | 15.12 | 21.98 | 24.27 | 26.87 | 28.85 | 26.43 | 28.10 |
| Chronos-Bolt small | 14.95 | 22.60 | 24.74 | 27.21 | 29.01 | 26.43 | 28.26 |
| Climatology | 31.63 | 29.14 | 29.23 | 25.22 | 26.44 | 27.03 | 31.18 |
| Persistence | 15.15 | 23.85 | 28.70 | 32.95 | 33.52 | 31.85 | 34.20 |
| Seasonal naive | 38.10 | 34.01 | 34.79 | 34.58 | 34.90 | 31.13 | 34.20 |

## Kanpur, MAE by horizon (days)

| Model | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| TimesFM 2.5 | 13.20 | 19.22 | 20.33 | 19.45 | 20.09 | 18.16 | 21.91 |
| LightGBM | 14.44 | 16.50 | 18.96 | 18.76 | 20.13 | 19.56 | 24.29 |
| Chronos-Bolt base | 13.79 | 20.13 | 20.89 | 20.56 | 21.39 | 20.19 | 24.21 |
| Chronos-Bolt small | 14.50 | 20.30 | 21.32 | 20.60 | 21.02 | 20.87 | 24.24 |
| Climatology | 20.49 | 18.71 | 20.22 | 18.21 | 18.33 | 16.25 | 22.03 |
| Persistence | 14.86 | 23.12 | 24.80 | 23.94 | 26.77 | 28.60 | 32.37 |
| Seasonal naive | 28.59 | 25.50 | 26.45 | 26.70 | 26.74 | 22.61 | 32.37 |

## Diebold-Mariano tests

Absolute-error loss, Harvey-Leybourne-Newbold correction, two-sided p-values from t(n-1), n = 52 origins. A negative statistic means the first model has the lower error. "Both" averages the two cities' losses at each origin. P-values are not adjusted for multiple comparisons. At horizon 7, persistence and seasonal naive copy the same day, so they are identical.

### Horizon 1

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

### Horizon 7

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
