"""Turn a simulation into the numbers that the web page shows."""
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
