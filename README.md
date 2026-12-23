# Flights lakehouse pipeline

A medallion-architecture data pipeline (bronze → silver → gold) over the public [OpenFlights](https://openflights.org/data) airports, airlines and routes data, with a **data-quality gate** that stops bad data before it reaches the reporting layer.

Transformations are plain SQL files run by a small Python orchestrator on **DuckDB**, so the whole thing runs on a laptop in about two seconds. The SQL uses `TRY_CAST`, `QUALIFY` and window functions, which keeps it close to Databricks SQL for a move to a Spark lakehouse.

![tests](https://github.com/sosornodev00/flights-lakehouse-pipeline/actions/workflows/ci.yml/badge.svg)

## Architecture

```mermaid
flowchart LR
    S[OpenFlights<br/>airports · airlines · routes] -->|download, land as-is| B[(Bronze<br/>raw text + lineage)]
    B -->|type, clean, dedupe| SV[(Silver<br/>typed tables)]
    SV --> Q{Quality gate<br/>11 checks}
    Q -->|critical failure| X[Stop run]
    Q -->|pass / warnings| G[(Gold<br/>route facts + marts)]
    G --> O[CSV exports<br/>+ quality report]
```

| Layer | What happens | Tables |
|---|---|---|
| **Bronze** | Raw files are landed untouched in `data/bronze/<source>/<run timestamp>/` and loaded as all-text tables with `_ingested_at` and `_source_file` lineage columns. | `bronze.airports`, `bronze.airlines`, `bronze.routes` |
| **Silver** | Typed columns, `\N` → `NULL`, placeholder rows removed, one row per key (latest ingestion wins), exact duplicates dropped. | `silver.airports`, `silver.airlines`, `silver.routes` |
| **Quality** | Each rule is a SQL query returning the rows that fail it. *Critical* failures raise and stop the run before gold; *warnings* are recorded. | `quality.results` → `output/quality_report.csv` |
| **Gold** | Route fact with geography and haversine distance, then marts for airport connectivity, country summary and the Bogotá network. | `gold.route_enriched`, `gold.airport_connectivity`, `gold.country_summary`, `gold.bog_network` |

## What the data shows

Results from the latest run (66,770 routes with both airports resolved; 52% international; median route length 1,199 km).

**Most connected airports by distinct destinations**

| Rank | Airport | Destinations | Airlines | Countries served |
|---:|---|---:|---:|---:|
| 1 | FRA · Frankfurt | 239 | 100 | 93 |
| 2 | CDG · Paris | 237 | 108 | 105 |
| 3 | AMS · Amsterdam | 232 | 79 | 79 |
| 4 | IST · Istanbul | 224 | 68 | 91 |
| 5 | ATL · Atlanta | 217 | 37 | 43 |

**Bogotá El Dorado (BOG)** ranks **#110 worldwide** and 4th in Latin America, behind Mexico City (93), São Paulo-Guarulhos (92) and Cancún (78):

- **74 destinations** in **23 countries**, served by **22 airlines**; 35 of the 74 destinations are international.
- Most competed route: **BOG–MIA**, with 5 airlines (AA, AV, LA, UA, US).
- Longest: **BOG–FRA**, 9,087 km.

Full tables are in [`output/`](output/).

## Data quality findings

The gate passes all critical checks on the real data and flags these warnings:

| Check | Failing rows | What it means |
|---|---:|---|
| `routes_src_airport_known` | 483 of 67,663 | Routes whose origin id has no airport record. They are excluded from gold. |
| `routes_dst_airport_known` | 488 of 67,663 | Same for destinations. |
| `routes_airline_known` | 479 of 67,663 | Routes whose airline id has no airline record. |
| `airlines_country_known` | 157 of 6,161 | Airline country doesn't match any airport country. One cause is shifted fields in the source: Avianca's row has callsign `" S.A."` and country `"AVIANCA"`. |
| `routes_not_self_loop` | 1 | A route whose origin equals its destination. |

## Run it

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m pipeline.run             # downloads the data and builds data/warehouse.duckdb
pytest -q                          # 7 tests on offline fixtures
```

`python -m pipeline.run --source path/to/folder` runs on local `.dat` files instead of downloading.

## Tests and CI

`tests/` runs the full pipeline on a small fixture built from real OpenFlights rows plus injected defects: a duplicate route, an unknown airport, a self-loop. The tests check cleaning, the quality findings, distances (BOG–MIA ≈ 2,435 km) and that a critical failure (an impossible latitude) stops the run.

GitHub Actions runs the tests on every push, then the full pipeline against the live source. It also runs weekly, and uploads the gold exports as an artifact.

## Project structure

```
pipeline/
  config.py      sources, column names, paths
  ingest.py      bronze: land + load raw files
  quality.py     quality rules and gate
  run.py         orchestrator (CLI)
sql/
  silver/        01_airports.sql, 02_airlines.sql, 03_routes.sql
  gold/          01_route_enriched.sql ... 04_bog_network.sql
tests/           fixtures + end-to-end tests
output/          gold exports and quality report from the last run
```

## Notes and limitations

- The OpenFlights route database is a snapshot from **June 2014** and is no longer updated, so the results describe that network, not today's.
- A "route" is an airline serving an airport pair; it says nothing about frequency or seats.
- Data: © OpenFlights contributors, [Open Database License](https://openflights.org/data#license).

## Author

**Santiago Torres Osorno**, Data Engineer · [GitHub](https://github.com/sosornodev00) · [LinkedIn](https://www.linkedin.com/in/sosorno00)
