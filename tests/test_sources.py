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
