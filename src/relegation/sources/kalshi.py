"""Kalshi market "Man Utd relegated from the Premier League 2026-27"."""
import pandas as pd
import requests

from relegation.sources.http import HEADERS

BASE = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = "KXEPLRELEGATION"
TICKER = "KXEPLRELEGATION-27-MUN"
MAX_SPREAD = 0.10  # dollars; above this the mid price says little


def _f(x) -> float | None:
    return float(x) if x not in (None, "") else None


def _value(bid, ask, last):
    if ask and bid is not None and ask - bid <= MAX_SPREAD + 1e-9:
        return (bid + ask) / 2
    return last


def parse_market(raw: dict) -> dict:
    m = raw["market"]
    bid, ask, last = _f(m.get("yes_bid_dollars")), _f(m.get("yes_ask_dollars")), _f(m.get("last_price_dollars"))
    return {"p": _value(bid, ask, last), "bid": bid, "ask": ask, "last": last}


def parse_candles(raw: dict) -> pd.DataFrame:
    """One row per daily candle: time = end of the candle (UTC), p = price."""
    rows = []
    for c in raw.get("candlesticks", []):
        bid = _f(c.get("yes_bid", {}).get("close_dollars"))
        ask = _f(c.get("yes_ask", {}).get("close_dollars"))
        last = _f(c.get("price", {}).get("close_dollars"))
        p = _value(bid, ask, last)
        if p is not None:
            rows.append({"time": pd.Timestamp(c["end_period_ts"], unit="s", tz="UTC"), "p": p})
    return pd.DataFrame(rows, columns=["time", "p"])


def current() -> dict:
    r = requests.get(f"{BASE}/markets/{TICKER}", headers=HEADERS, timeout=30)
    r.raise_for_status()
    return parse_market(r.json())


def history(start: pd.Timestamp = pd.Timestamp("2026-07-01", tz="UTC")) -> pd.DataFrame:
    params = {"start_ts": int(start.timestamp()), "end_ts": int(pd.Timestamp.now(tz="UTC").timestamp()),
              "period_interval": 1440}
    r = requests.get(f"{BASE}/series/{SERIES}/markets/{TICKER}/candlesticks", params=params,
                     headers=HEADERS, timeout=30)
    r.raise_for_status()
    return parse_candles(r.json())
