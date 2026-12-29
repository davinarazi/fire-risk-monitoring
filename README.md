# Fire Risk Monitoring

A daily data pipeline that ranks 210 regencies in Sumatra and Kalimantan by land-fire risk, so a plantation operations manager knows where to send the patrol team first.

> The client is fictional. The data is real. A satellite hotspot is not a confirmed fire.

## Business problem

Patrol teams are limited and the area is large. Hotspots, weather, and smoke are published separately, so it is hard to decide which location comes first. This project combines them into one risk score per regency, twice a day.

## Architecture

```mermaid
flowchart LR
  A[NASA FIRMS<br/>hotspots] --> D[Python ingestion]
  B[Open-Meteo<br/>weather, PM2.5] --> D
  C[geoBoundaries<br/>regency map] --> D
  D --> E[(BigQuery raw)]
  E --> F[dbt silver]
  F --> G[dbt gold<br/>risk score]
  G --> H[Web map]
  G --> I[Looker Studio<br/>trends]
```

Airflow will run the pipeline at 05:30 and 17:00 WIB.

## Status

- [x] Regency list with province and location
- [x] Hotspot ingestion with retries and logging
- [ ] Weather and PM2.5 ingestion
- [ ] BigQuery raw tables
- [ ] dbt silver and gold models with tests
- [ ] Airflow schedule
- [ ] Web map and trend dashboard
- [ ] Historical backtest with Spark

## How to run

```bash
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m ingestion.ambil_titik_panas
```

Put your free [NASA FIRMS key](https://firms.modaps.eosdis.nasa.gov/api/map_key/) in `.env`.

## Data sources

- Hotspots: NASA FIRMS, VIIRS NOAA-20
- Weather and air quality: Open-Meteo, non-commercial use
- Boundaries: geoBoundaries. Regencies from BPS and OCHA (CC BY 3.0 IGO), provinces under ODbL 1.0