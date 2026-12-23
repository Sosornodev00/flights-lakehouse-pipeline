"""Bronze layer: land the raw files untouched and load them as all-text tables."""
from __future__ import annotations

import logging
import shutil
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import duckdb

from . import config

log = logging.getLogger(__name__)


def land_file(name: str, run_ts: str, source_dir: Path | None = None) -> Path:
    """Copy one raw file into data/bronze/<name>/<run_ts>/ and return its path.

    With source_dir the file is copied from disk (used by tests and offline runs);
    otherwise it is downloaded from the OpenFlights repository.
    """
    spec = config.SOURCES[name]
    target_dir = config.BRONZE_DIR / name / run_ts
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / spec["file"]

    if source_dir is not None:
        shutil.copyfile(source_dir / spec["file"], target)
    else:
        url = f"{config.BASE_URL}/{spec['file']}"
        log.info("downloading %s", url)
        with urllib.request.urlopen(url, timeout=60) as resp, open(target, "wb") as out:
            shutil.copyfileobj(resp, out)
    return target


def load_bronze(con: duckdb.DuckDBPyConnection, name: str, path: Path, run_ts: str) -> int:
    """Load a landed file as text columns plus lineage columns. Returns row count."""
    cols = config.SOURCES[name]["columns"]
    col_spec = "{" + ", ".join(f"'{c}': 'VARCHAR'" for c in cols) + "}"
    con.execute("CREATE SCHEMA IF NOT EXISTS bronze")
    con.execute(
        f"""
        CREATE OR REPLACE TABLE bronze.{name} AS
        SELECT *,
               CAST(? AS TIMESTAMP) AS _ingested_at,
               ? AS _source_file
        FROM read_csv(?, header = false, columns = {col_spec},
                      quote = '"', escape = '"', all_varchar = true)
        """,
        [run_ts.replace("T", " ").replace("Z", ""), path.name, str(path)],
    )
    return con.execute(f"SELECT count(*) FROM bronze.{name}").fetchone()[0]


def run(con: duckdb.DuckDBPyConnection, source_dir: Path | None = None) -> dict[str, int]:
    run_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    counts = {}
    for name in config.SOURCES:
        path = land_file(name, run_ts, source_dir)
        # timestamp in the folder name uses no colons (Windows-safe); rebuild it for SQL
        ts_sql = f"{run_ts[:10]} {run_ts[11:13]}:{run_ts[13:15]}:{run_ts[15:17]}"
        counts[name] = load_bronze(con, name, path, ts_sql)
        log.info("bronze.%s: %s rows", name, f"{counts[name]:,}")
    return counts
