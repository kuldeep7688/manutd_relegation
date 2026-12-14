import numpy as np
import pytest

from relegation.backtest import brier, calibration_table, log_loss, checkpoint_dates
import pandas as pd


def test_brier_and_log_loss():
    p = np.array([0.9, 0.1, 0.5])
    y = np.array([1, 0, 1])
    assert brier(p, y) == pytest.approx((0.01 + 0.01 + 0.25) / 3)
    assert log_loss(p, y) == pytest.approx(-(np.log(0.9) + np.log(0.9) + np.log(0.5)) / 3)


def test_log_loss_survives_certain_wrong_prediction():
    assert np.isfinite(log_loss(np.array([0.0]), np.array([1])))


def test_calibration_table_buckets_by_predicted_probability():
    p = np.array([0.05, 0.07, 0.95, 0.92, 0.5])
    y = np.array([0, 1, 1, 1, 0])
    t = calibration_table(p, y, edges=[0, 0.1, 0.9, 1.0001])
    assert list(t["n"]) == [2, 1, 2]
    assert t["observed"].iloc[0] == pytest.approx(0.5)
    assert t["predicted"].iloc[2] == pytest.approx(0.935)


def test_checkpoint_dates_split_after_n_matches():
    dates = pd.to_datetime(["2024-08-10"] * 10 + ["2024-08-17"] * 10 + ["2024-08-24"] * 10)
    season = pd.DataFrame({"date": dates})
    cps = checkpoint_dates(season, matchweeks=[1, 2])
    assert cps == [pd.Timestamp("2024-08-11"), pd.Timestamp("2024-08-18")]


def test_leave_one_season_out_picks_settings_without_the_held_out_season():
    from relegation.backtest import leave_one_season_out
    m1, m2 = "hl1_r1.0_p1.0_s0.1_d0.1", "hl2_r1.0_p1.0_s0.1_d0.1"
    rows = []
    # Brier per season (y=1): m1 -> s1 0.01, s2 0.64, s3 0.01 ; m2 -> s1 0.81, s2 0.04, s3 0.25
    for season, p1, p2 in [("s1", 0.9, 0.1), ("s2", 0.2, 0.8), ("s3", 0.9, 0.5)]:
        rows += [dict(season=season, mw=5, model=m1, team="A", p=p1, y=1),
                 dict(season=season, mw=5, model=m2, team="A", p=p2, y=1)]
    out = leave_one_season_out(pd.DataFrame(rows)).set_index("season")
    assert out.loc["s1", "model"] == m2  # trained on s2+s3: m1 0.65, m2 0.29
    assert out.loc["s2", "model"] == m1  # trained on s1+s3: m1 0.02, m2 1.06
    assert out.loc["s1", "brier"] == pytest.approx(0.81)
