import json
from pathlib import Path

import pandas as pd
import pytest

from relegation.sources import footballdata, fpl

FIX = Path(__file__).parent / "fixtures"


def test_footballdata_parses_goals_xg_and_closing_probabilities():
    df = footballdata.parse(FIX / "E0_sample.csv", season="2627")
    assert len(df) == 2  # blank trailing row dropped
    row = df.iloc[1]
    assert (row.home, row.away, row.hg, row.ag) == ("MUN", "TOT", 1, 1)
    assert row.date == pd.Timestamp("2026-08-22")
    assert row.hxg == pytest.approx(1.1)
    # closing odds turned into probabilities that sum to 1 (margin removed)
    assert row.p_home + row.p_draw + row.p_away == pytest.approx(1.0)
    assert row.p_home > row.p_away
    assert row.season == "2627"


def test_footballdata_old_season_has_no_xg():
    df = footballdata.parse(FIX / "E0_old_sample.csv", season="1920")
    assert df.hxg.isna().all() and df.axg.isna().all()
    assert df.iloc[0].home == "LIV"


def test_fpl_marks_provisional_results_as_played():
    raw = json.loads((FIX / "fpl_sample.json").read_text())
    df = fpl.parse(raw["teams"], raw["fixtures"])
    assert len(df) == 4
    played = df[df.played]
    assert list(played.fpl_id) == [1, 2]  # id 3 has started but is not finished
    r = played.iloc[1]
    assert (r.home, r.away, r.hg, r.ag) == ("COV", "MUN", 1, 2)


def test_fpl_unscheduled_fixture_has_no_date():
    raw = json.loads((FIX / "fpl_sample.json").read_text())
    df = fpl.parse(raw["teams"], raw["fixtures"])
    assert pd.isna(df.set_index("fpl_id").loc[4, "kickoff"])
    assert not df.set_index("fpl_id").loc[4, "played"]


def test_footballdata_old_season_uses_average_pre_match_odds_and_two_digit_years():
    df = footballdata.parse(FIX / "E0_0809_sample.csv", season="0809")
    r = df.iloc[0]
    assert (r.home, r.away) == ("BOL", "STK")
    assert r.date == pd.Timestamp("2008-08-16")
    expected = (1 / 1.75) / (1 / 1.75 + 1 / 3.3 + 1 / 4.6)
    assert r.p_home == pytest.approx(expected)


def test_footballdata_without_odds_gives_nan_probabilities():
    df = footballdata.parse(FIX / "E0_noodds_sample.csv", season="0203")
    assert df.p_home.isna().all()
    assert df.iloc[0].home == "BLB"


def test_footballdata_keeps_rows_with_extra_trailing_fields():
    df = footballdata.parse(FIX / "E0_extra_fields_sample.csv", season="0304")
    assert len(df) == 2
    assert df.iloc[1].home == "FUL"
