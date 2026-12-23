"""Data-quality checks on the silver layer.

Each check is a SQL query that returns the rows that FAIL the rule.
Critical failures stop the pipeline before gold is built; warnings are recorded.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

import duckdb

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Check:
    name: str
    table: str
    severity: str  # "critical" or "warning"
    failing_rows_sql: str
    description: str


CHECKS = [
    Check("airports_id_not_null", "silver.airports", "critical",
          "SELECT * FROM silver.airports WHERE airport_id IS NULL",
          "Every airport has an id"),
    Check("airports_id_unique", "silver.airports", "critical",
          "SELECT airport_id FROM silver.airports GROUP BY airport_id HAVING COUNT(*) > 1",
          "Airport ids are unique"),
    Check("airports_coordinates_in_range", "silver.airports", "critical",
          "SELECT * FROM silver.airports WHERE latitude NOT BETWEEN -90 AND 90 "
          "OR longitude NOT BETWEEN -180 AND 180 OR latitude IS NULL OR longitude IS NULL",
          "Latitude and longitude are valid"),
    Check("airports_iata_format", "silver.airports", "warning",
          "SELECT * FROM silver.airports WHERE iata IS NOT NULL AND NOT regexp_matches(iata, '^[A-Z0-9]{3}$')",
          "IATA codes have 3 characters"),
    Check("airlines_id_unique", "silver.airlines", "critical",
          "SELECT airline_id FROM silver.airlines GROUP BY airline_id HAVING COUNT(*) > 1",
          "Airline ids are unique"),
    Check("airlines_country_known", "silver.airlines", "warning",
          "SELECT * FROM silver.airlines WHERE country IS NOT NULL "
          "AND country NOT IN (SELECT DISTINCT country FROM silver.airports WHERE country IS NOT NULL)",
          "Airline country matches a known country"),
    Check("routes_stops_valid", "silver.routes", "critical",
          "SELECT * FROM silver.routes WHERE stops IS NULL OR stops < 0",
          "Stops is a non-negative number"),
    Check("routes_src_airport_known", "silver.routes", "warning",
          "SELECT r.* FROM silver.routes r LEFT JOIN silver.airports a ON r.src_airport_id = a.airport_id "
          "WHERE a.airport_id IS NULL",
          "Origin airport exists in airports"),
    Check("routes_dst_airport_known", "silver.routes", "warning",
          "SELECT r.* FROM silver.routes r LEFT JOIN silver.airports a ON r.dst_airport_id = a.airport_id "
          "WHERE a.airport_id IS NULL",
          "Destination airport exists in airports"),
    Check("routes_airline_known", "silver.routes", "warning",
          "SELECT r.* FROM silver.routes r LEFT JOIN silver.airlines a ON r.airline_id = a.airline_id "
          "WHERE a.airline_id IS NULL",
          "Airline exists in airlines"),
    Check("routes_not_self_loop", "silver.routes", "warning",
          "SELECT * FROM silver.routes WHERE src_airport_id = dst_airport_id",
          "Origin and destination differ"),
]


class QualityError(RuntimeError):
    pass


def run(con: duckdb.DuckDBPyConnection, checks: list[Check] = CHECKS) -> list[dict]:
    con.execute("CREATE SCHEMA IF NOT EXISTS quality")
    results = []
    for c in checks:
        failed = con.execute(f"SELECT COUNT(*) FROM ({c.failing_rows_sql})").fetchone()[0]
        total = con.execute(f"SELECT COUNT(*) FROM {c.table}").fetchone()[0]
        status = "pass" if failed == 0 else ("fail" if c.severity == "critical" else "warn")
        results.append({
            "check": c.name, "table": c.table, "severity": c.severity,
            "failed_rows": failed, "total_rows": total, "status": status,
            "description": c.description,
        })
        level = logging.INFO if status == "pass" else logging.WARNING
        log.log(level, "%-32s %-5s %s/%s failing", c.name, status, f"{failed:,}", f"{total:,}")

    con.execute("CREATE OR REPLACE TABLE quality.results (check_name VARCHAR, table_name VARCHAR, "
                "severity VARCHAR, failed_rows BIGINT, total_rows BIGINT, status VARCHAR, description VARCHAR)")
    con.executemany("INSERT INTO quality.results VALUES (?, ?, ?, ?, ?, ?, ?)",
                    [list(r.values()) for r in results])

    critical = [r["check"] for r in results if r["status"] == "fail"]
    if critical:
        raise QualityError(f"critical checks failed: {', '.join(critical)}")
    return results
