import numpy as np
import pytest

from relegation.ratings import Ratings
from relegation.simulate import simulate_season

TEAMS = [f"T{i:02d}" for i in range(20)]


def _ratings(strength=None):
    s = strength or {t: 0.0 for t in TEAMS}
    return Ratings(mu=0.25, home_adv=0.25, attack=dict(s), defence=dict(s))


def _rest_of_season(teams):
    return [(h, a) for h in teams for a in teams if h != a]


def _base(teams, pts=None):
    return {t: dict(pts=(pts or {}).get(t, 0), gd=0, gf=0) for t in teams}


def test_relegation_probabilities_sum_to_three_and_positions_to_one():
    res = simulate_season(_base(TEAMS), _rest_of_season(TEAMS)[:100], _ratings(), sigma=0.1,
                          n_sims=4000, seed=1)
    p_rel = sum(res.p_relegated(t) for t in TEAMS)
    assert p_rel == pytest.approx(3.0)
    for t in TEAMS:
        assert res.position_probs(t).sum() == pytest.approx(1.0)


def test_same_seed_gives_same_result():
    args = (_base(TEAMS), _rest_of_season(TEAMS)[:50], _ratings())
    a = simulate_season(*args, sigma=0.1, n_sims=1000, seed=7).p_relegated("T00")
    b = simulate_season(*args, sigma=0.1, n_sims=1000, seed=7).p_relegated("T00")
    assert a == b


def test_no_fixtures_left_gives_certain_outcome():
    pts = {t: 100 - i for i, t in enumerate(TEAMS)}
    res = simulate_season(_base(TEAMS, pts), [], _ratings(), sigma=0.1, n_sims=200, seed=0)
    assert res.p_relegated("T19") == 1.0
    assert res.p_relegated("T16") == 0.0


def test_weaker_team_is_relegated_more_often():
    s = {t: 0.0 for t in TEAMS}
    s["T00"] = -0.5
    res = simulate_season(_base(TEAMS), _rest_of_season(TEAMS), _ratings(s), sigma=0.05,
                          n_sims=2000, seed=3)
    assert res.p_relegated("T00") > 3 * res.p_relegated("T01")


def test_relegation_chance_falls_with_final_points():
    res = simulate_season(_base(TEAMS), _rest_of_season(TEAMS), _ratings(), sigma=0.1,
                          n_sims=4000, seed=5)
    curve = res.p_relegated_by_points("T05")
    pts = sorted(k for k, (p, n) in curve.items() if n >= 100)
    probs = [curve[k][0] for k in pts]
    assert probs[0] > probs[-1]
    assert all(b <= a + 0.05 for a, b in zip(probs, probs[1:]))


def test_next_match_what_if_orders_win_draw_loss():
    fixtures = _rest_of_season(TEAMS)
    res = simulate_season(_base(TEAMS), fixtures, _ratings(), sigma=0.1, n_sims=6000, seed=11)
    w = res.what_if("T03", fixture_index=next(i for i, f in enumerate(fixtures) if "T03" in f))
    assert w["win"]["p_relegated"] < w["draw"]["p_relegated"] < w["loss"]["p_relegated"]
    assert w["win"]["p"] + w["draw"]["p"] + w["loss"]["p"] == pytest.approx(1.0)


def test_draw_inflation_in_simulation_matches_match_model():
    from relegation.match_model import outcome_probs
    teams = ["A", "B"]
    r = Ratings(mu=0.25, home_adv=0.25, attack={"A": 0.0, "B": 0.0}, defence={"A": 0.0, "B": 0.0})
    res = simulate_season(_base(teams), [("A", "B")], r, sigma=0.0, n_sims=200_000, seed=2,
                          draw_inflation=0.25)
    draws = (res.home_goals[:, 0] == res.away_goals[:, 0]).mean()
    _, expected, _ = outcome_probs(*r.expected_goals("A", "B"), draw_inflation=0.25)
    assert draws == pytest.approx(expected, abs=0.004)
