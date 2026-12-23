"""Orchestrates the pipeline: bronze -> silver -> quality gate -> gold -> exports.

Usage:
    python -m pipeline.run                 # download from OpenFlights
    python -m pipeline.run --source DIR    # use local .dat files (offline / tests)
"""
from __future__ import annotations

import argparse
import logging
import time
from pathlib import Path

import duckdb

from . import config, ingest, quality

log = logging.getLogger("pipeline")


def run_sql_folder(con: duckdb.DuckDBPyConnection, folder: Path) -> None:
    for sql_file in sorted(folder.glob("*.sql")):
        t0 = time.perf_counter()
        con.execute(sql_file.read_text(encoding="utf-8"))
        log.info("%s/%s (%.2fs)", folder.name, sql_file.name, time.perf_counter() - t0)


def export(con: duckdb.DuckDBPyConnection, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    for table in config.EXPORTS:
        target = out_dir / f"{table}.csv"
        con.execute(f"COPY gold.{table} TO '{target.as_posix()}' (HEADER, DELIMITER ',')")
    con.execute(f"COPY quality.results TO '{(out_dir / 'quality_report.csv').as_posix()}' (HEADER, DELIMITER ',')")
    log.info("exports written to %s", out_dir)


def main(source_dir: Path | None = None, warehouse: Path = config.WAREHOUSE,
         out_dir: Path = config.OUTPUT_DIR) -> duckdb.DuckDBPyConnection:
    warehouse.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(warehouse))
    ingest.run(con, source_dir)
    run_sql_folder(con, config.SQL_DIR / "silver")
    quality.run(con)
    run_sql_folder(con, config.SQL_DIR / "gold")
    export(con, out_dir)
    return con


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)-7s %(message)s")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--source", type=Path, help="folder with airports.dat, airlines.dat, routes.dat")
    args = p.parse_args()
    main(args.source).close()
