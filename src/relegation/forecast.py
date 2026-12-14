"""One forecast: table as of a date + fitted ratings + season simulation."""
import json
import numpy as np
import pandas as pd

from relegation.data import deductions
from relegation.paths import CONFIG
from relegation.ratings import fit_ratings
from relegation.simulate import SimResult, simulate_season
from relegation.table import league_table


def load_params() -> dict:
    return json.loads((CONFIG / "model.json").read_text())


def previous_seasons(season: str, k: int) -> list[str]:
    start = int(season[:2])
    return [f"{y:02d}{y + 1:02d}" for y in range(start - k, start)]


def season_teams(history: pd.DataFrame, season: str) -> set[str]:
    s = history[history.season == season]
    return set(s.home) | set(s.away)


def promoted_teams(history: pd.DataFrame, season: str) -> set[str]:
    prev = previous_seasons(season, 1)[0]
    if not (history.season == prev).any():
        return set()
    return season_teams(history, season) - season_teams(history, prev)


def _first_season_ratings(history: pd.DataFrame, season: str) -> list[tuple[float, float]]:
    s = history[history.season == season]
    r = fit_ratings(s, asof=s.date.max() + pd.Timedelta(days=1), teams=sorted(season_teams(history, season)),
                    half_life_days=1e6, ridge=0.5, xg_weight=0.0)
    return [(r.attack[t], r.defence[t]) for t in promoted_teams(history, season)]


_prior_cache: dict[tuple[int, str], tuple[float, float]] = {}


def promoted_prior(history: pd.DataFrame, season: str) -> tuple[float, float]:
    """Mean (attack, defence) of promoted teams over their whole first season.

    Uses only seasons that finished before `season`, so a backtest never sees
    the future.
    """
    key = (id(history), season)
    if key not in _prior_cache:
        done = sorted(s for s in set(history.season) if s < season)
        vals = [v for s in done for v in _first_season_ratings(history, s)]
        a = np.array(vals) if vals else np.array([[-0.25, -0.2]])
        _prior_cache[key] = (float(a[:, 0].mean()), float(a[:, 1].mean()))
    return _prior_cache[key]


def season_state(history, season, asof, fixtures=None):
    """Return (table, remaining fixtures) for `season` as of `asof`."""
    s = history[history.season == season]
    played = s[s.date < asof]
    if fixtures is None:
        rest = s[s.date >= asof]
        fixtures = list(zip(rest.home, rest.away))
    teams = sorted(set(s.home) | set(s.away) | {t for f in fixtures for t in f})
    rows = league_table(
        zip(played.home, played.away, played.hg.astype(int), played.ag.astype(int)),
        teams=teams,
        deductions=deductions(season, asof),
    )
    table = {r["team"]: {"pts": r["pts"], "gd": r["gd"], "gf": r["gf"]} for r in rows}
    return table, list(fixtures)


def new_team_priors(teams, prior: tuple[float, float], scale: float) -> dict[str, tuple[float, float]]:
    """Prior ratings for promoted teams: the promoted-team average times scale."""
    return {t: (prior[0] * scale, prior[1] * scale) for t in teams}


def prepare(history, season, asof, params, fixtures=None):
    """Return (table, remaining fixtures, fitted ratings) as of `asof`."""
    table, remaining = season_state(history, season, asof, fixtures)
    window = history[history.season.isin(previous_seasons(season, params["window_seasons"]) + [season])]
    prior = promoted_prior(history, season)
    new_teams = set(table) - season_teams(history, previous_seasons(season, 1)[0])
    ratings = fit_ratings(window, asof=asof, teams=list(table), half_life_days=params["half_life_days"],
                          ridge=params["ridge"], xg_weight=params["xg_weight"],
                          priors=new_team_priors(new_teams, prior, params["promoted_prior_scale"]))
    return table, remaining, ratings


def forecast(history, season, asof, params=None, fixtures=None, n_sims=None, seed=None) -> SimResult:
    p = params or load_params()
    table, remaining, ratings = prepare(history, season, asof, p, fixtures)
    return simulate_season(table, remaining, ratings, sigma=p["sigma"],
                           n_sims=n_sims or p["n_sims"], seed=p["seed"] if seed is None else seed,
                           draw_inflation=p["draw_inflation"])
