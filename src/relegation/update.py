"""One full update: data -> model -> JSON files for the web page.

Run: python -m relegation.update [--rebuild-history]
"""
import argparse
import hashlib
import json
import math
import traceback

import pandas as pd

from relegation.backfill import backfill
from relegation.data import CURRENT, load_all
from relegation.forecast import forecast, load_params, season_state
from relegation.paths import SITE_DATA
from relegation.site_data import team_summary, tightness
from relegation.sources import kalshi, opta

TEAM = "MUN"


def collect(fetch, previous: dict | None, now: pd.Timestamp) -> dict:
    """Run fetch(). If it fails, keep the previous value and mark it stale."""
    try:
        return {**fetch(), "stale": False, "fetched": now.isoformat()}
    except Exception as e:  # one broken source must not stop the update
        base = dict(previous or {"p": None, "fetched": None})
        return {**base, "stale": True, "error": f"{type(e).__name__}: {e}"}


def _clean(x):
    if isinstance(x, float) and math.isnan(x):
        return None
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return x


def to_json(obj) -> str:
    """Strict JSON (browsers reject NaN): NaN becomes null."""
    return json.dumps(_clean(obj), indent=1, allow_nan=False, default=float) + "\n"


def _read(path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def _params_hash(params: dict) -> str:
    keep = {k: v for k, v in params.items() if k not in ("n_sims", "seed")}
    return hashlib.sha1(json.dumps(keep, sort_keys=True).encode()).hexdigest()[:10]


def _table_info(history, fixtures, asof) -> dict:
    table, _ = season_state(history, CURRENT, asof, fixtures)
    order = sorted(table, key=lambda t: (-table[t]["pts"], -table[t]["gd"], -table[t]["gf"]))
    s = history[history.season == CURRENT]
    played = int(((s.home == TEAM) | (s.away == TEAM)).sum())
    me = table[TEAM]
    return {"position": order.index(TEAM) + 1, "points": me["pts"], "gd": me["gd"], "played": played,
            "points_of_17th": table[order[16]]["pts"], "gap_to_17th": table[order[16]]["pts"] - me["pts"]}


def _model_history(history, fixtures, params, prev_hist, rebuild) -> list[dict]:
    phash = _params_hash(params)
    cached = prev_hist.get("model", {})
    old = cached.get("points", []) if (cached.get("params") == phash and not rebuild) else []
    after = pd.Timestamp(old[-1]["date"]) if old else None
    new = backfill(history, CURRENT, fixtures, TEAM, params, after=after)
    rows = old + [{"date": r.date.strftime("%Y-%m-%d"), "p": round(r.p, 4), "result": r.result}
                  for r in new.itertuples()]
    return {"params": phash, "points": rows}


def run(rebuild: bool = False) -> None:
    now = pd.Timestamp.now(tz="UTC")
    params = load_params()
    prev_latest = _read(SITE_DATA / "latest.json")
    prev_hist = _read(SITE_DATA / "history.json")

    history, remaining = load_all()
    remaining = remaining.sort_values("kickoff", kind="stable").reset_index(drop=True)
    fixtures = list(zip(remaining.home, remaining.away))
    asof = now.tz_convert(None).normalize() + pd.Timedelta(days=1)

    res = forecast(history, CURRENT, asof, params=params, fixtures=fixtures)
    summary = team_summary(res, TEAM, fixtures)
    nxt = remaining[(remaining.home == TEAM) | (remaining.away == TEAM)].iloc[0]
    summary["next_match"]["kickoff"] = nxt.kickoff.isoformat() if pd.notna(nxt.kickoff) else None

    k_now = collect(kalshi.current, prev_latest.get("kalshi"), now)
    try:
        k_hist = [{"time": r.time.isoformat(), "p": round(r.p, 4)} for r in kalshi.history().itertuples()]
    except Exception:
        traceback.print_exc()
        k_hist = prev_hist.get("kalshi", [])
    o = opta.load_manual()
    o_last = o.iloc[-1]

    latest = {
        "updated": now.isoformat(),
        "team": TEAM,
        "model": {**summary, "params": params},
        "table": _table_info(history, fixtures, asof),
        "tightness": tightness(history, CURRENT),
        "kalshi": {**k_now, "market": kalshi.TICKER,
                   "url": "https://kalshi.com/markets/kxeplrelegation/epl-relegation"},
        "opta": {"p": float(o_last.p), "time": o_last.time.isoformat(), "source": o_last.source,
                 "page": opta.PAGE},
    }
    hist = {
        "model": _model_history(history, fixtures, params, prev_hist, rebuild),
        "kalshi": k_hist,
        "opta": [{"time": r.time.isoformat(), "p": r.p, "source": r.source, "note": r.note}
                 for r in o.itertuples()],
    }
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    (SITE_DATA / "latest.json").write_text(to_json(latest))
    (SITE_DATA / "history.json").write_text(to_json(hist))
    print(f"MUN relegation: model {summary['p_relegated']:.1%} | kalshi {k_now.get('p')} | opta {o_last.p:.1%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild-history", action="store_true")
    run(rebuild=ap.parse_args().rebuild_history)


if __name__ == "__main__":
    main()
