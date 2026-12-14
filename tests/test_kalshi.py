import json
from pathlib import Path

import pandas as pd
import pytest

from relegation.sources import kalshi

FIX = Path(__file__).parent / "fixtures"


def test_current_price_is_mid_of_bid_and_ask():
    raw = json.loads((FIX / "kalshi_market.json").read_text())
    q = kalshi.parse_market(raw)
    assert q["p"] == pytest.approx((0.17 + 0.18) / 2)
    assert q["bid"] == 0.17 and q["ask"] == 0.18


def test_daily_history_rules():
    raw = json.loads((FIX / "kalshi_candles.json").read_text())
    h = kalshi.parse_candles(raw)
    # 2026-07-18: bid 0, ask 0.10 -> spread 0.10 is allowed -> mid 0.05
    assert h.iloc[0].p == pytest.approx(0.05)
    assert h.iloc[0].time == pd.Timestamp("2026-07-18 04:00", tz="UTC")
    # 2026-07-23: bid 0, ask 0.06 -> mid 0.03
    assert h.iloc[1].p == pytest.approx(0.03)
    # the wide-spread candle without a trade is skipped
    assert len(h) == 3
    # last day: bid 0.20 ask 0.21
    assert h.iloc[-1].p == pytest.approx(0.205)


def test_wide_spread_falls_back_to_last_trade():
    raw = {"candlesticks": [{"end_period_ts": 1785000000, "yes_bid": {"close_dollars": "0.10"},
                             "yes_ask": {"close_dollars": "0.40"}, "price": {"close_dollars": "0.22"}}]}
    assert kalshi.parse_candles(raw).iloc[0].p == pytest.approx(0.22)
