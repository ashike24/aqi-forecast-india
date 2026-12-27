# Data

`daily.csv` has one row per city and day (calendar days in Asia/Kolkata).

| Column | Meaning | Unit |
|---|---|---|
| date, city | Day and city (Delhi 28.61, 77.21; Kanpur 26.45, 80.33) | |
| pm25, pm10 | Mean of the hourly concentrations (at least 16 hourly values) | µg/m³ |
| temperature, humidity, wind_speed | Daily mean at 2 m / 2 m / 10 m | °C, %, km/h |
| precipitation | Daily total | mm |

**These PM values are not measurements.** They are estimates from the Copernicus
Atmosphere Monitoring Service (CAMS) model for the grid cell containing each
point, served by the [Open-Meteo Air Quality API](https://open-meteo.com/en/docs/air-quality-api).
They can differ substantially from ground monitors, and they are smoother than
station readings. Weather comes from the
[Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api),
which is also model reanalysis.

The PM record starts where the API's archive starts for these locations
(4 August 2022, 05:00 IST; that first day averages 19 hourly values).

## Cleaning

The archive has an outage from 17:00 on 13 December to 04:00 on 16 December 2022
in both cities: PM2.5 falls to below 1 µg/m³ and then jumps back. Hours with PM2.5
below 2 µg/m³ are treated as missing (no other hours in the record are that low).
Days left with too few hours are filled with the previous day's value, for gaps of
at most 3 days.

Rebuild with `python -m src.data`.
