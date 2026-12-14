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
