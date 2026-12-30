# Fire Risk Monitoring

An end-to-end data pipeline that ranks 210 regencies in Sumatra and Kalimantan by land-fire risk, so a plantation operations manager knows where to send the patrol team first.

**[Open the live map](https://davinarazi.github.io/fire-risk-monitoring/)** · [How the score works](https://davinarazi.github.io/fire-risk-monitoring/penjelasan.html) (both in Indonesian)

![Map of fire risk per regency](docs/peta.png)

> The client is fictional. The data is real. A satellite hotspot is not a confirmed fire.

## Business problem

Patrol teams are limited and the area is large. Hotspots, weather, and smoke are published by different sources, so it is hard to decide which location comes first. This project combines them into one score per regency, with the reasons behind it and a suggested action.

| Status | Score | Suggested action |
| --- | --- | --- |
| High | 60 to 100 | Send a patrol today |
| Medium | 40 to 59 | Add patrols, prepare water and equipment |
| Low | 0 to 39 | Monitor as usual |

## Architecture

```mermaid
flowchart LR
  A[NASA FIRMS<br/>hotspots] --> D[Python ingestion]
  B[Open-Meteo<br/>weather, PM2.5] --> D
  C[geoBoundaries<br/>regency map] --> D
  D --> R[Raw files]
  R --> E[(BigQuery<br/>raw)]
  E --> F[dbt silver<br/>views]
  F --> G[dbt gold<br/>tables]
  G --> H[JSON export]
  H --> I[GitHub Pages<br/>map]
  A -->|every hour| J[Today's hotspots]
  J --> I
```

Airflow runs two pipelines:

| Pipeline | Schedule (WIB) | Output |
| --- | --- | --- |
| `pipeline_kebakaran` | 05:30 and 17:00 | Risk score for all 210 regencies |
| `titik_panas_tiap_jam` | Every hour | Today's hotspots, with a warning when a regency has 10 or more |

The map also shows a three-day rain forecast, a Google Maps route to each hotspot, and a log of every update with what was new. The forecast is for information only and is not part of the score.

**Stack:** Python, Airflow, Docker, BigQuery, dbt, Spark, Leaflet, GitHub Actions. Running cost: Rp0.

## Risk score

| Signal | Points |
| --- | --- |
| Hotspots in the last three days | 0, 20 (1 to 2), 35 (3 to 4), 45 (5 to 9), 55 (10 to 19), 65 (20 to 49), 80 (50 or more) |
| Strongest fire that day, in megawatts | 0, 5 (10 to below 50), 10 (50 or more) |
| Consecutive days with less than 1 mm of rain | 0, 5 (3 to 6), 10 (7 or more) |

PM2.5 is shown on the map but not scored, because it did not improve the result. If hotspot or rain data is missing, the regency is marked as incomplete instead of low risk.

### Does it work?

My first rule was only tested per province. When I tested it per regency, a High score caught just 26% of events, so I rebuilt it.

Spark turns 227 million hourly rain and PM2.5 values and 524,000 hotspots into 260,000 regency-days, from August 2022 to December 2025. I set the new points using data up to 2024, then tested them on 2025. An event means at least 10 vegetation hotspots in the regency within the next three days.

| Test year 2025 | Events caught (recall) | Correct warnings (precision) | High regencies per day |
| --- | --- | --- | --- |
| First rule, High from 50 | 26% | 52% | 3.6 |
| **Current rule, High from 60** | **39%** | **49%** | **5.8** |
| Current rule, Medium and High together | 66% | 26% | 18.6 |

Accuracy is not used here, because most days have no event and always predicting "no fire" would look good. The rule still misses many events, mostly in regencies with no recent hotspots.

To reproduce it, install `requirements-spark.txt` in its own environment (Java 17 is needed) and download the yearly NOAA-20 files for Indonesia from [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/country/) to `data/historis/titik_panas/`. Then run the modules in `spark_jobs/` in this order: `panas_harian`, `unduh_grid`, `cuaca_harian`, `uji_skor`.

## Data model

| Layer | Models |
| --- | --- |
| Raw | `raw_titik_panas`, `raw_cuaca`, `raw_kualitas_udara`, `raw_batas_wilayah` |
| Silver | `stg_titik_panas`, `stg_cuaca`, `stg_kualitas_udara`, `stg_kabupaten` |
| Gold | `fct_titik_panas`, `fct_kondisi_harian`, `fct_prakiraan_hujan`, `dim_kabupaten`, `dim_tanggal`, `dim_satelit`, `mart_risiko_harian`, `mart_tren_bulanan` |

dbt tests check unique keys, missing values, valid statuses, and that every day has exactly 210 regencies. If a test fails, the map is not updated.

## Design decisions

- **Twice a day, not streaming.** The satellite passes about twice a day and NASA needs up to three hours to publish. The hourly check shows new hotspots sooner without recalculating a score from half a day of data.
- **Morning score uses yesterday.** At 05:30 today's data is incomplete, so a score for today would be too low.
- **Raw files are the source of truth.** BigQuery Sandbox tables expire after 60 days, so the loader can rebuild them from the files.
- **Views for silver, tables for gold.** The sandbox does not allow `MERGE` and storage is limited.
- **Website data lives on a separate `data` branch.** Hourly updates do not fill the code history.

## Lessons learned

- **A download that froze only in Python.** Weather requests worked with `curl` but hung in Python. The cause was the size of the TLS handshake: about 1,500 bytes with the newer key exchange, and 517 bytes after limiting it to one curve. A small `requests` adapter fixed it.
- **Hotspot times lose their leading zeros.** `631` means 06:31 UTC. Without padding, detections land at the wrong time.
- **No hotspot does not mean no fire.** Clouds can hide one, so the map never claims an area is safe.

## Limitations

- It is a prioritisation tool, not a live fire alarm. A fire that starts just after a satellite pass can take about 15 hours to appear.
- Weather and PM2.5 come from models, with one point per regency.
- Airflow runs on a laptop, so updates stop when it is off. The map shows when it was last checked.

## How to run

You need Python 3.12, Docker, a free [NASA FIRMS key](https://firms.modaps.eosdis.nasa.gov/api/map_key/), and a BigQuery Sandbox project.

1. Install the packages and create your `.env`:

   ```bash
   python3.12 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   cp .env.example .env
   ```

2. Fill in `.env`. `GITHUB_TOKEN` is optional and only used to update the website. To publish your own copy, change the repository name in `utils/github_data.py` and `site/index.html`.
3. In BigQuery, create a dataset named `fire_risk` in `asia-southeast2`. Save a service account key as `secrets/gcp-key.json`, then set your project ID in `dbt/profiles.yml`.
4. From [geoBoundaries](https://www.geoboundaries.org/), download the Indonesia ADM1 and ADM2 GeoJSON files. Save them as `provinsi.geojson` and `kabupaten.geojson` in `data/raw/batas_wilayah/`.
5. Build the regency list and start Airflow:

   ```bash
   python -m ingestion.daftar_kabupaten
   docker compose up -d --build
   ```

6. Open http://localhost:8081 and trigger `pipeline_kebakaran`.

## Roadmap

- [x] Daily pipeline, risk score, and public map
- [x] Hourly hotspot check
- [x] Historical backtest per regency with Spark
- [ ] Monthly trend dashboard in Looker Studio
- [ ] Machine learning probability next to the score (a first trial beat the rule by a small margin)

## Data sources

- Hotspots: NASA FIRMS, VIIRS NOAA-20
- Weather and air quality: Open-Meteo, non-commercial use
- Boundaries: geoBoundaries. Regencies from BPS and OCHA (CC BY 3.0 IGO), provinces under ODbL 1.0
