import numpy as np
import pandas as pd

from relegation.backfill import backfill

TEAMS = ["A", "B", "C", "D"]


def _history():
    rows, day = [], pd.Timestamp("2025-08-01")
    # last season: everyone equal
    for h in TEAMS:
        for a in TEAMS:
            if h != a:
                rows.append(dict(season="2526", date=day, home=h, away=a, hg=1, ag=1, hxg=np.nan, axg=np.nan))
                day += pd.Timedelta(days=3)
    # this season: A loses every match, two match dates
    rows += [
        dict(season="2627", date=pd.Timestamp("2026-08-15"), home="A", away="B", hg=0, ag=3, hxg=np.nan, axg=np.nan),
        dict(season="2627", date=pd.Timestamp("2026-08-15"), home="C", away="D", hg=1, ag=1, hxg=np.nan, axg=np.nan),
        dict(season="2627", date=pd.Timestamp("2026-08-22"), home="C", away="A", hg=3, ag=0, hxg=np.nan, axg=np.nan),
        dict(season="2627", date=pd.Timestamp("2026-08-22"), home="B", away="D", hg=1, ag=1, hxg=np.nan, axg=np.nan),
    ]
    return pd.DataFrame(rows)


PARAMS = dict(half_life_days=180, ridge=5.0, promoted_prior_scale=1.0, sigma=0.1, xg_weight=0.5,
              draw_inflation=0.15, window_seasons=3, n_sims=2000, backfill_sims=2000, seed=1)


def test_backfill_gives_one_point_per_match_date_plus_season_start():
    remaining = [("A", "D"), ("D", "A"), ("B", "C"), ("C", "B")]
    h = backfill(_history(), "2627", remaining, team="A", params=PARAMS)
    assert list(h.date) == [pd.Timestamp("2026-08-15"), pd.Timestamp("2026-08-16"), pd.Timestamp("2026-08-23")]
    assert h.p.between(0, 1).all()
    # A lost both matches, so its relegation chance rises
    assert h.p.iloc[-1] > h.p.iloc[0]


def test_backfill_marks_the_teams_results():
    remaining = [("A", "D"), ("D", "A"), ("B", "C"), ("C", "B")]
    h = backfill(_history(), "2627", remaining, team="A", params=PARAMS)
    assert list(h.result.fillna("")) == ["", "L 0-3 v B (H)", "L 0-3 v C (A)"]


def test_backfill_can_skip_dates_already_computed():
    remaining = [("A", "D"), ("D", "A"), ("B", "C"), ("C", "B")]
    h = backfill(_history(), "2627", remaining, team="A", params=PARAMS, after=pd.Timestamp("2026-08-16"))
    assert list(h.date) == [pd.Timestamp("2026-08-23")]
