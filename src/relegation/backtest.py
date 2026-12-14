"""Test the model on past seasons and pick its settings.

Run: python -m relegation.backtest [--write-config]
"""
import argparse
import itertools
import json
from dataclasses import replace

import numpy as np
import pandas as pd

from relegation.data import ALL_SEASONS, deductions
from relegation.forecast import load_params, prepare, season_teams
from relegation.match_model import outcome_probs
from relegation.paths import CONFIG, REPORTS
from relegation.ratings import fit_ratings
from relegation.simulate import simulate_season
from relegation.table import league_table

# Every season from 2002-03 (2002-03 has only 2 seasons of data before it).
TEST_SEASONS = [f"{y:02d}{y + 1:02d}" for y in range(2, 26)]
# Seasons where the table after 14 games was as tight as 2026-27 or tighter (std of points).
TIGHT_SEASONS = ["0203", "0809", "1011"]
MATCHWEEKS = [5, 10, 15, 20, 25, 30, 35]
GRID = {
    "half_life_days": [90, 180, 365],
    "ridge": [5.0, 10.0, 20.0],
    "promoted_prior_scale": [0.0, 0.5, 1.0],
    "sigma": [0.10, 0.15],
    "draw_inflation": [0.15],
}
BT_SIMS = 4000


def brier(p: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((p - y) ** 2))


def log_loss(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def calibration_table(p, y, edges=(0, 0.05, 0.15, 0.3, 0.5, 0.7, 0.85, 0.95, 1.0001)) -> pd.DataFrame:
    df = pd.DataFrame({"p": p, "y": y})
    df["bucket"] = pd.cut(df.p, bins=list(edges), right=False)
    t = df.groupby("bucket", observed=False).agg(n=("y", "size"), predicted=("p", "mean"), observed=("y", "mean"))
    return t.reset_index()


def checkpoint_dates(season_matches: pd.DataFrame, matchweeks) -> list[pd.Timestamp]:
    """Date just after the (10 x matchweek)-th match of the season."""
    dates = season_matches.date.sort_values().reset_index(drop=True)
    return [dates.iloc[10 * mw - 1] + pd.Timedelta(days=1) for mw in matchweeks]


def relegated_teams(history: pd.DataFrame, season: str) -> set[str]:
    s = history[history.season == season]
    rows = league_table(zip(s.home, s.away, s.hg, s.ag), teams=season_teams(history, season),
                        deductions=deductions(season))
    return {r["team"] for r in rows[-3:]}


def model_name(hl, ridge, ps, sigma, di) -> str:
    return f"hl{hl}_r{ridge}_p{ps}_s{sigma}_d{di}"


def parse_model_name(name: str) -> dict:
    hl, r, p, s, d = name.split("_")
    return dict(half_life_days=int(hl[2:]), ridge=float(r[1:]), promoted_prior_scale=float(p[1:]),
                sigma=float(s[1:]), draw_inflation=float(d[1:]))


def _records(res, table, season, mw, model, actual):
    return [dict(season=season, mw=mw, model=model, team=t, p=res.p_relegated(t), y=int(t in actual))
            for t in table]


def run(history: pd.DataFrame, base: dict, seasons=TEST_SEASONS, grid=GRID) -> tuple[pd.DataFrame, pd.DataFrame]:
    rel_rows, match_rows = [], []
    for season in seasons:
        s = history[history.season == season].sort_values("date")
        actual = relegated_teams(history, season)
        for mw, asof in zip(MATCHWEEKS, checkpoint_dates(s, MATCHWEEKS)):
            for hl, ridge, ps in itertools.product(grid["half_life_days"], grid["ridge"],
                                                   grid["promoted_prior_scale"]):
                params = {**base, "half_life_days": hl, "ridge": ridge, "promoted_prior_scale": ps}
                table, remaining, ratings = prepare(history, season, asof, params)
                for sigma, di in itertools.product(grid["sigma"], grid["draw_inflation"]):
                    res = simulate_season(table, remaining, ratings, sigma, BT_SIMS, seed=1, draw_inflation=di)
                    rel_rows += _records(res, table, season, mw, model_name(hl, ridge, ps, sigma, di), actual)
                # match check: the next 10 matches against closing odds
                nxt = s[s.date >= asof].head(10)
                for m in nxt.itertuples():
                    res_idx = 0 if m.hg > m.ag else (1 if m.hg == m.ag else 2)
                    for di in grid["draw_inflation"]:
                        probs = outcome_probs(*ratings.expected_goals(m.home, m.away), draw_inflation=di)
                        match_rows.append(dict(season=season, mw=mw, model=f"hl{hl}_r{ridge}_p{ps}_d{di}",
                                               ours=probs[res_idx], market=[m.p_home, m.p_draw, m.p_away][res_idx],
                                               ours_draw=probs[1], is_draw=int(res_idx == 1)))
            # baseline 1: equal strength (league scoring level only)
            eq = replace(ratings, attack={t: 0.0 for t in ratings.attack}, defence={t: 0.0 for t in ratings.defence})
            res = simulate_season(table, remaining, eq, 0.0, BT_SIMS, seed=1)
            rel_rows += _records(res, table, season, mw, "baseline_equal", actual)
            # baseline 2: this season's results only, no prior, no decay
            cur = fit_ratings(s, asof=asof, teams=list(table), half_life_days=1e6, ridge=0.5, xg_weight=0.0)
            res = simulate_season(table, remaining, cur, 0.0, BT_SIMS, seed=1)
            rel_rows += _records(res, table, season, mw, "baseline_current_form", actual)
        print(f"season {season} done", flush=True)
    return pd.DataFrame(rel_rows), pd.DataFrame(match_rows)


def summarise(rel: pd.DataFrame) -> pd.DataFrame:
    g = rel.groupby("model")
    return pd.DataFrame({
        "brier": g.apply(lambda d: brier(d.p.to_numpy(), d.y.to_numpy()), include_groups=False),
        "log_loss": g.apply(lambda d: log_loss(d.p.to_numpy(), d.y.to_numpy()), include_groups=False),
    }).sort_values("brier")


def leave_one_season_out(rel: pd.DataFrame) -> pd.DataFrame:
    """For each season: pick the best grid model on the other seasons, score it on this one."""
    grid = rel[rel.model.str.startswith("hl")]
    out = []
    for season in sorted(grid.season.unique()):
        best = summarise(grid[grid.season != season]).index[0]
        d = grid[(grid.season == season) & (grid.model == best)]
        out.append({"season": season, "model": best, "brier": brier(d.p.to_numpy(), d.y.to_numpy())})
    return pd.DataFrame(out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write-config", action="store_true", help="save the best settings of all runs")
    ap.add_argument("--grid", help="JSON grid that replaces GRID, e.g. '{\"ridge\": [20, 40]}' (other keys keep GRID)")
    ap.add_argument("--tag", default="", help="suffix for the output files, so runs can be combined")
    args = ap.parse_args()
    from relegation.data import load_all

    history, _ = load_all()
    base = load_params()
    grid = {**GRID, **json.loads(args.grid)} if args.grid else GRID
    rel, matches = run(history, base, grid=grid)
    REPORTS.mkdir(exist_ok=True)
    rel.to_csv(REPORTS / f"backtest_relegation{args.tag}.csv", index=False)
    matches.to_csv(REPORTS / f"backtest_matches{args.tag}.csv", index=False)
    rel_all, _ = load_results()
    summary = summarise(rel_all)
    print(summary.head(12).to_string())
    best = summary[summary.index.str.startswith("hl")].index[0]
    if args.write_config:
        base.update(parse_model_name(best))
        (CONFIG / "model.json").write_text(json.dumps(base, indent=2) + "\n")
        print("wrote", base)


def load_results() -> tuple[pd.DataFrame, pd.DataFrame]:
    """All backtest runs combined (files backtest_relegation*.csv)."""
    rel = pd.concat([pd.read_csv(f, dtype={"season": str}) for f in sorted(REPORTS.glob("backtest_relegation*.csv"))])
    mat = pd.concat([pd.read_csv(f, dtype={"season": str}) for f in sorted(REPORTS.glob("backtest_matches*.csv"))])
    keys_r, keys_m = ["season", "mw", "model", "team"], ["season", "mw", "model", "ours", "market"]
    return rel.drop_duplicates(keys_r).reset_index(drop=True), mat.drop_duplicates(keys_m).reset_index(drop=True)


if __name__ == "__main__":
    main()
