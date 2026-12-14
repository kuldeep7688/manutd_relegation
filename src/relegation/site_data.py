"""Turn a simulation into the numbers that the web page shows."""
import numpy as np
import pandas as pd

from relegation.simulate import SimResult


def points_target(res: SimResult, team: str, min_share: float = 0.01) -> list[dict]:
    """P(relegated) for each final points total that happens in >= min_share of simulations."""
    n = res.points.shape[0]
    rows = []
    for k, (p, count) in sorted(res.p_relegated_by_points(team).items()):
        if count / n >= min_share:
            rows.append({"points": k, "p_relegated": round(p, 4), "share": round(count / n, 4)})
    return rows


def team_summary(res: SimResult, team: str, fixtures: list[tuple[str, str]]) -> dict:
    nxt = next(i for i, f in enumerate(fixtures) if team in f)
    home, away = fixtures[nxt]
    w = res.what_if(team, nxt)
    pts = res.points[:, res.teams.index(team)]
    return {
        "p_relegated": res.p_relegated(team),
        "position_probs": [round(float(x), 4) for x in res.position_probs(team)],
        "expected_points": round(float(pts.mean()), 1),
        "points_p10_p90": [int(x) for x in (sorted(pts)[len(pts) // 10], sorted(pts)[9 * len(pts) // 10])],
        "points_target": points_target(res, team),
        "next_match": {
            "opponent": away if team == home else home,
            "venue": "H" if team == home else "A",
            "p_win": w["win"]["p"], "p_draw": w["draw"]["p"], "p_loss": w["loss"]["p"],
            "rel_if_win": w["win"]["p_relegated"],
            "rel_if_draw": w["draw"]["p_relegated"],
            "rel_if_loss": w["loss"]["p_relegated"],
        },
        "n_sims": int(pts.shape[0]),
    }


def _after_n_games(season_matches, n: int) -> dict:
    """Points spread and draw rate over each team's first n games of a season."""
    s = season_matches.sort_values("date", kind="stable")
    home = pd.DataFrame({"date": s.date, "team": s.home, "gf": s.hg, "ga": s.ag})
    away = pd.DataFrame({"date": s.date, "team": s.away, "gf": s.ag, "ga": s.hg})
    tg = pd.concat([home, away]).sort_values("date", kind="stable")
    tg = tg.groupby("team").head(n)
    tg = tg[tg.groupby("team").team.transform("size") == n]
    pts = np.select([tg.gf > tg.ga, tg.gf == tg.ga], [3, 1], 0)
    table = pd.Series(pts, index=tg.team.to_numpy()).groupby(level=0).sum()
    return {"spread": int(table.max() - table.min()), "std": round(float(table.std(ddof=0)), 2),
            "draw_rate": round(float((tg.gf == tg.ga).mean()), 3), "teams": int(len(table))}


def tightness(history: pd.DataFrame, season: str) -> dict:
    """How tight `season` is, compared with every season in `history` after the same number of games."""
    cur = history[history.season == season]
    games = int(pd.concat([cur.home, cur.away]).value_counts().min())
    rows = []
    for s in sorted(history.season.unique()):
        r = _after_n_games(history[history.season == s], games)
        if r["teams"] >= 3:
            rows.append({"season": s, **r})
    me = next(r for r in rows if r["season"] == season)
    return {
        "games": games,
        "current": me,
        "n_seasons": len(rows),
        "rank_spread": 1 + sum(r["spread"] < me["spread"] for r in rows),  # 1 = tightest
        "rank_std": 1 + sum(r["std"] < me["std"] for r in rows),
        "rank_draws": 1 + sum(r["draw_rate"] > me["draw_rate"] for r in rows),  # 1 = most draws
        "seasons": rows,
    }
