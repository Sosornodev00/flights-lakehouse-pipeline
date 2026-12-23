"""Sources, schemas and paths for the pipeline."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
BRONZE_DIR = DATA_DIR / "bronze"
WAREHOUSE = DATA_DIR / "warehouse.duckdb"
SQL_DIR = ROOT / "sql"
OUTPUT_DIR = ROOT / "output"

BASE_URL = "https://raw.githubusercontent.com/jpatokal/openflights/master/data"

# OpenFlights files have no header row, so the column names live here.
SOURCES = {
    "airports": {
        "file": "airports.dat",
        "columns": [
            "airport_id", "name", "city", "country", "iata", "icao",
            "latitude", "longitude", "altitude_ft", "utc_offset", "dst",
            "tz_database", "type", "source",
        ],
    },
    "airlines": {
        "file": "airlines.dat",
        "columns": ["airline_id", "name", "alias", "iata", "icao", "callsign", "country", "active"],
    },
    "routes": {
        "file": "routes.dat",
        "columns": [
            "airline", "airline_id", "src_airport", "src_airport_id",
            "dst_airport", "dst_airport_id", "codeshare", "stops", "equipment",
        ],
    },
}

# Gold tables exported to CSV after each run.
EXPORTS = ["airport_connectivity", "country_summary", "bog_network"]
