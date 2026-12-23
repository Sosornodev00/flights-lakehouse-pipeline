"""End-to-end tests on a small fixture built from real OpenFlights rows, plus injected defects."""
import shutil
from pathlib import Path

import pytest

from pipeline import config, quality, run

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture()
def con(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "BRONZE_DIR", tmp_path / "bronze")
    c = run.main(source_dir=FIXTURES, warehouse=tmp_path / "wh.duckdb", out_dir=tmp_path / "out")
    yield c
    c.close()


def one(con, sql):
    return con.execute(sql).fetchone()[0]


def test_bronze_keeps_every_raw_row(con):
    assert one(con, "SELECT COUNT(*) FROM bronze.routes") == 9
    assert one(con, "SELECT COUNT(*) FROM bronze.airlines") == 4


def test_silver_cleans_and_types(con):
    # placeholder airline -1 is dropped, exact duplicate route is removed
    assert one(con, "SELECT COUNT(*) FROM silver.airlines") == 3
    assert one(con, "SELECT COUNT(*) FROM silver.routes") == 8
    assert one(con, "SELECT typeof(latitude) FROM silver.airports LIMIT 1") == "DOUBLE"
    assert one(con, "SELECT is_codeshare FROM silver.routes WHERE airline_code = 'CM'") is True


def test_quality_flags_known_defects(con):
    status = dict(con.execute("SELECT check_name, failed_rows FROM quality.results").fetchall())
    assert status["routes_dst_airport_known"] == 1      # BOG -> ZZZ
    assert status["routes_not_self_loop"] == 1          # CTG -> CTG
    assert status["airports_coordinates_in_range"] == 0
    # The source's Avianca row has shifted fields (country = "AVIANCA"); Copa's Panama has no airport in the fixture.
    check = next(c for c in quality.CHECKS if c.name == "airlines_country_known")
    flagged = {r[0] for r in con.execute(f"SELECT country FROM ({check.failing_rows_sql})").fetchall()}
    assert flagged == {"AVIANCA", "Panama"}


def test_gold_distance_is_correct(con):
    km = one(con, "SELECT distance_km FROM gold.route_enriched WHERE src_code='BOG' AND dst_code='MIA' LIMIT 1")
    assert 2430 < km < 2440  # great-circle BOG-MIA is about 2,435 km


def test_gold_excludes_unresolved_and_self_loops(con):
    assert one(con, "SELECT COUNT(*) FROM gold.route_enriched WHERE dst_code IN ('ZZZ')") == 0
    assert one(con, "SELECT COUNT(*) FROM gold.route_enriched WHERE src_code = dst_code") == 0


def test_bog_network(con):
    rows = dict(con.execute("SELECT destination, airlines FROM gold.bog_network").fetchall())
    assert rows == {"MIA": 2, "MDE": 2, "CTG": 1}


def test_critical_check_stops_pipeline(tmp_path, monkeypatch):
    bad = tmp_path / "bad"
    shutil.copytree(FIXTURES, bad)
    text = (bad / "airports.dat").read_text(encoding="utf-8").replace("4.70159", "123.0")
    (bad / "airports.dat").write_text(text, encoding="utf-8")
    monkeypatch.setattr(config, "BRONZE_DIR", tmp_path / "bronze")
    with pytest.raises(quality.QualityError, match="airports_coordinates_in_range"):
        run.main(source_dir=bad, warehouse=tmp_path / "wh.duckdb", out_dir=tmp_path / "out")
