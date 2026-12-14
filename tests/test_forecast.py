import numpy as np
import pandas as pd
import pytest

from relegation.forecast import promoted_teams, season_state, previous_seasons


def _m(season, date, h, a, hg, ag):
    return dict(season=season, date=pd.Timestamp(date), home=h, away=a, hg=hg, ag=ag,
                hxg=np.nan, axg=np.nan)


HIST = pd.DataFrame([
    _m("2324", "2023-09-01", "EVE", "ARS", 1, 0),
    _m("2324", "2023-12-01", "ARS", "EVE", 2, 0),
    _m("2324", "2024-05-01", "EVE", "NFO", 0, 0),
    _m("2425", "2024-09-01", "IPS", "ARS", 0, 1),
])


def test_previous_seasons():
    assert previous_seasons("2627", 3) == ["2324", "2425", "2526"]
    assert previous_seasons("2021", 1) == ["1920"]


def test_promoted_teams_are_new_to_the_league():
    assert promoted_teams(HIST, "2425") == {"IPS"}


def test_season_state_splits_played_and_remaining_at_asof_with_deductions():
    table, remaining = season_state(HIST, "2324", asof=pd.Timestamp("2024-01-01"))
    assert set(table) == {"EVE", "ARS", "NFO"}
    # EVE: W then L = 3 pts, minus 10 announced on 2023-11-17
    assert table["EVE"]["pts"] == 3 - 10
    assert table["ARS"] == {"pts": 3, "gd": 1, "gf": 2}
    assert remaining == [("EVE", "NFO")]


def test_season_state_uses_given_fixtures_for_current_season():
    fixtures = [("ARS", "IPS")]
    table, remaining = season_state(HIST, "2425", asof=pd.Timestamp("2024-12-01"), fixtures=fixtures)
    assert remaining == fixtures
    assert table["IPS"]["pts"] == 0


def test_promoted_prior_scale_zero_treats_new_teams_like_others():
    from relegation.forecast import new_team_priors
    priors = new_team_priors({"IPS", "ARS"}, prior=(-0.3, -0.2), scale=0.0)
    assert priors == {"IPS": (0.0, 0.0), "ARS": (0.0, 0.0)}
    assert new_team_priors({"IPS"}, prior=(-0.3, -0.2), scale=0.5) == {"IPS": (-0.15, -0.1)}
