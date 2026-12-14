"""Our model's relegation chance for one team after every match date of a season.

Each point uses only the matches played before its `asof` date.
"""
import pandas as pd

from relegation.forecast import forecast


def _result_label(m, team: str) -> str:
    home = m.home == team
    gf, ga = (m.hg, m.ag) if home else (m.ag, m.hg)
    letter = "W" if gf > ga else ("D" if gf == ga else "L")
    opp = m.away if home else m.home
    return f"{letter} {gf}-{ga} v {opp} ({'H' if home else 'A'})"


def backfill(history: pd.DataFrame, season: str, remaining: list[tuple[str, str]], team: str,
             params: dict, after: pd.Timestamp | None = None) -> pd.DataFrame:
    """remaining: fixtures not yet played at all (they come after every asof).

    after: compute only the points with a date later than this (the rest are cached).
    """
    s = history[history.season == season].sort_values("date")
    dates = sorted(s.date.unique())
    # Season start, then the day after each match date.
    asofs = [pd.Timestamp(dates[0])] + [pd.Timestamp(d) + pd.Timedelta(days=1) for d in dates]
    if after is not None:
        asofs = [a for a in asofs if a > after]
    rows = []
    for asof in asofs:
        later = s[s.date >= asof]
        fixtures = list(zip(later.home, later.away)) + list(remaining)
        res = forecast(history, season, asof, params=params, fixtures=fixtures,
                       n_sims=params["backfill_sims"])
        day = s[(s.date == asof - pd.Timedelta(days=1)) & ((s.home == team) | (s.away == team))]
        rows.append({
            "date": asof,
            "p": res.p_relegated(team),
            "result": _result_label(day.iloc[0], team) if len(day) else None,
        })
    return pd.DataFrame(rows, columns=["date", "p", "result"])
