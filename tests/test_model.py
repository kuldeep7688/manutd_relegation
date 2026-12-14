import numpy as np
import pandas as pd
import pytest

from relegation.match_model import outcome_probs
from relegation.ratings import Ratings, fit_ratings


def _synthetic(n_rounds=6, seed=0):
    """Double round robin, repeated, from known ratings."""
    rng = np.random.default_rng(seed)
    att = {"A": 0.4, "B": 0.1, "C": -0.1, "D": -0.4}
    dfn = {"A": 0.3, "B": 0.1, "C": -0.1, "D": -0.3}
    rows, day = [], pd.Timestamp("2025-08-01")
    for _ in range(n_rounds):
        for h in att:
            for a in att:
                if h == a:
                    continue
                lh = np.exp(0.25 + 0.25 + att[h] - dfn[a])
                la = np.exp(0.25 + att[a] - dfn[h])
                rows.append(dict(date=day, home=h, away=a, hg=rng.poisson(lh), ag=rng.poisson(la),
                                 hxg=np.nan, axg=np.nan))
                day += pd.Timedelta(days=1)
    return pd.DataFrame(rows), att, dfn


def test_fit_recovers_team_order():
    df, att, dfn = _synthetic(n_rounds=20)
    r = fit_ratings(df, asof=df.date.max() + pd.Timedelta(days=1), teams=list(att),
                    half_life_days=10_000, ridge=0.1)
    assert sorted(att, key=r.attack.get) == ["D", "C", "B", "A"]
    assert sorted(dfn, key=r.defence.get) == ["D", "C", "B", "A"]
    assert r.home_adv == pytest.approx(0.25, abs=0.1)


def test_fit_ignores_matches_on_or_after_asof():
    df, att, _ = _synthetic()
    cut = df.date.iloc[30]
    r1 = fit_ratings(df, asof=cut, teams=list(att), half_life_days=180, ridge=1.0)
    r2 = fit_ratings(df[df.date < cut], asof=cut, teams=list(att), half_life_days=180, ridge=1.0)
    assert r1.attack == pytest.approx(r2.attack)


def test_team_without_matches_gets_its_prior():
    df, att, _ = _synthetic()
    r = fit_ratings(df, asof=df.date.max() + pd.Timedelta(days=1), teams=list(att) + ["NEW"],
                    half_life_days=180, ridge=1.0, priors={"NEW": (-0.3, -0.2)})
    assert r.attack["NEW"] == pytest.approx(-0.3, abs=1e-4)
    assert r.defence["NEW"] == pytest.approx(-0.2, abs=1e-4)


def test_xg_moves_the_target():
    df, att, _ = _synthetic()
    asof = df.date.max() + pd.Timedelta(days=1)
    base = fit_ratings(df, asof=asof, teams=list(att), half_life_days=180, ridge=1.0)
    df2 = df.copy()
    df2["hxg"] = np.where(df2.home == "D", 4.0, df2.hg)  # D creates many chances at home
    df2["axg"] = df2.ag.astype(float)
    more = fit_ratings(df2, asof=asof, teams=list(att), half_life_days=180, ridge=1.0, xg_weight=0.5)
    assert more.attack["D"] > base.attack["D"]


def test_expected_goals_use_home_advantage():
    r = Ratings(mu=0.2, home_adv=0.3, attack={"A": 0.0, "B": 0.0}, defence={"A": 0.0, "B": 0.0})
    lh, la = r.expected_goals("A", "B")
    assert lh == pytest.approx(np.exp(0.5)) and la == pytest.approx(np.exp(0.2))


def test_outcome_probs_sum_to_one_and_favour_stronger_side():
    ph, pd_, pa = outcome_probs(1.8, 0.9)
    assert ph + pd_ + pa == pytest.approx(1.0, abs=1e-6)
    assert ph > pa
    ph2, _, pa2 = outcome_probs(1.3, 1.3)
    assert ph2 == pytest.approx(pa2)


def test_draw_inflation_raises_draw_chance_and_keeps_sum():
    _, d0, _ = outcome_probs(1.4, 1.1)
    ph, d1, pa = outcome_probs(1.4, 1.1, draw_inflation=0.2)
    assert d1 > d0
    assert ph + d1 + pa == pytest.approx(1.0)
