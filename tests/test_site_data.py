import numpy as np
import pandas as pd
import pytest

from relegation.ratings import Ratings
from relegation.simulate import simulate_season
from relegation.site_data import points_target, team_summary

TEAMS = [f"T{i:02d}" for i in range(20)]


def _res():
    fixtures = [(h, a) for h in TEAMS for a in TEAMS if h != a]
    r = Ratings(mu=0.25, home_adv=0.25, attack={t: 0.0 for t in TEAMS}, defence={t: 0.0 for t in TEAMS})
    table = {t: dict(pts=0, gd=0, gf=0) for t in TEAMS}
    return simulate_season(table, fixtures, r, sigma=0.1, n_sims=5000, seed=3), fixtures


def test_points_target_lists_common_totals_and_falls():
    res, _ = _res()
    pt = points_target(res, "T05", min_share=0.01)
    assert all(row["share"] >= 0.01 for row in pt)
    pts = [row["points"] for row in pt]
    assert pts == sorted(pts)
    assert pt[0]["p_relegated"] > pt[-1]["p_relegated"]


def test_team_summary_has_next_match_what_if_and_positions():
    res, fixtures = _res()
    s = team_summary(res, "T03", fixtures)
    nm = s["next_match"]
    assert nm["opponent"] in TEAMS and nm["venue"] in ("H", "A")
    assert nm["p_win"] + nm["p_draw"] + nm["p_loss"] == pytest.approx(1.0)
    assert nm["rel_if_win"] < nm["rel_if_loss"]
    assert len(s["position_probs"]) == 20
    assert s["p_relegated"] == pytest.approx(sum(s["position_probs"][-3:]))
    assert s["expected_points"] > 0
