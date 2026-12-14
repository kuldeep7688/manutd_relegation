from pathlib import Path

import pandas as pd
import pytest

from relegation.sources import opta

FIX = Path(__file__).parent / "fixtures"


def test_parse_sums_18th_to_20th_for_man_utd():
    r = opta.parse_html((FIX / "opta_table.html").read_text())
    assert r["p"] == pytest.approx((13.85 + 13.40 + 11.10) / 100)
    assert r["predicted_points"] == pytest.approx(39.26)


def test_parse_fails_loudly_when_table_is_missing():
    with pytest.raises(ValueError):
        opta.parse_html("<html><body>no table</body></html>")


def test_manual_history_has_date_value_and_source():
    h = opta.load_manual()
    assert {"time", "p", "source", "note"} <= set(h.columns)
    assert h.p.between(0, 1).all()
    assert h.source.str.startswith("http").all()
    assert isinstance(h.time.iloc[0], pd.Timestamp)
    assert h.time.is_monotonic_increasing
