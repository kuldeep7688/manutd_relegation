"""League table for real results, and vectorised ranking for simulations.

Order: points, then goal difference, then goals scored. Teams that are still
level get a random order (the real next tiebreaks, head-to-head and play-offs,
almost never matter for 18th place).
"""
from collections.abc import Iterable

import numpy as np


def league_table(
    results: Iterable[tuple[str, str, int, int]],
    teams: Iterable[str],
    deductions: dict[str, int] | None = None,
) -> list[dict]:
    rows = {
        t: dict(team=t, played=0, won=0, drawn=0, lost=0, gf=0, ga=0, gd=0, pts=0)
        for t in teams
    }
    for home, away, hg, ag in results:
        for team, gf, ga in ((home, hg, ag), (away, ag, hg)):
            r = rows[team]
            r["played"] += 1
            r["gf"] += gf
            r["ga"] += ga
            if gf > ga:
                r["won"] += 1
                r["pts"] += 3
            elif gf == ga:
                r["drawn"] += 1
                r["pts"] += 1
            else:
                r["lost"] += 1
    for team, points in (deductions or {}).items():
        rows[team]["pts"] -= points
    for r in rows.values():
        r["gd"] = r["gf"] - r["ga"]
    ordered = sorted(rows.values(), key=lambda r: (-r["pts"], -r["gd"], -r["gf"], r["team"]))
    for i, r in enumerate(ordered, start=1):
        r["pos"] = i
    return ordered


def rank_positions(
    points: np.ndarray, gd: np.ndarray, gf: np.ndarray, rng: np.random.Generator
) -> np.ndarray:
    """Return the finishing position (1 = top) of each team in each simulation.

    All inputs have shape (n_sims, n_teams).
    """
    noise = rng.random(points.shape)
    # lexsort sorts by the last key first; negate so that bigger is better.
    order = np.lexsort((noise, -gf, -gd, -points), axis=1)
    positions = np.empty_like(order)
    rows = np.arange(points.shape[0])[:, None]
    positions[rows, order] = np.arange(1, points.shape[1] + 1)
    return positions
