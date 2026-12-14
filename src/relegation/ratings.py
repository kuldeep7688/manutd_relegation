"""Attack and defence ratings (538 style), fitted by weighted Poisson regression.

For a match, the expected goals are:
    home: exp(mu + home_adv + attack[home] - defence[away])
    away: exp(mu            + attack[away] - defence[home])

A higher defence rating means the team concedes fewer goals.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.optimize import minimize


@dataclass
class Ratings:
    mu: float
    home_adv: float
    attack: dict[str, float]
    defence: dict[str, float]

    def expected_goals(self, home: str, away: str) -> tuple[float, float]:
        lh = np.exp(self.mu + self.home_adv + self.attack[home] - self.defence[away])
        la = np.exp(self.mu + self.attack[away] - self.defence[home])
        return float(lh), float(la)


def adjusted_goals(goals: pd.Series, xg: pd.Series, xg_weight: float) -> np.ndarray:
    """Mix goals and xG. If a match has no xG, use goals only."""
    g = goals.to_numpy(dtype=float)
    x = xg.to_numpy(dtype=float)
    return np.where(np.isnan(x), g, (1 - xg_weight) * g + xg_weight * x)


def fit_ratings(
    matches: pd.DataFrame,
    asof: pd.Timestamp,
    teams: list[str],
    half_life_days: float,
    ridge: float,
    xg_weight: float = 0.5,
    priors: dict[str, tuple[float, float]] | None = None,
) -> Ratings:
    """Fit ratings with the matches played before asof.

    priors maps a team to (attack, defence). The ridge penalty pulls each
    rating toward its prior; teams without a prior are pulled toward 0.
    """
    priors = priors or {}
    m = matches[matches.date < asof]
    age = (asof - m.date).dt.days.to_numpy(dtype=float)
    w = 0.5 ** (age / half_life_days)
    keep = w > 1e-3
    m, w = m[keep], w[keep]

    names = sorted(set(teams) | set(m.home) | set(m.away))
    idx = {t: i for i, t in enumerate(names)}
    n = len(names)
    hi = m.home.map(idx).to_numpy()
    ai = m.away.map(idx).to_numpy()
    yh = adjusted_goals(m.hg, m.hxg, xg_weight)
    ya = adjusted_goals(m.ag, m.axg, xg_weight)
    prior_att = np.array([priors.get(t, (0.0, 0.0))[0] for t in names])
    prior_def = np.array([priors.get(t, (0.0, 0.0))[1] for t in names])

    def nll(x):
        mu, home, att, dfn = x[0], x[1], x[2 : 2 + n], x[2 + n :]
        log_lh = mu + home + att[hi] - dfn[ai]
        log_la = mu + att[ai] - dfn[hi]
        lh, la = np.exp(log_lh), np.exp(log_la)
        f = np.sum(w * (lh - yh * log_lh + la - ya * log_la))
        f += ridge * (np.sum((att - prior_att) ** 2) + np.sum((dfn - prior_def) ** 2))
        gh, ga = w * (lh - yh), w * (la - ya)
        g = np.zeros_like(x)
        g[0] = gh.sum() + ga.sum()
        g[1] = gh.sum()
        g_att = np.bincount(hi, gh, n) + np.bincount(ai, ga, n)
        g_def = -np.bincount(ai, gh, n) - np.bincount(hi, ga, n)
        g[2 : 2 + n] = g_att + 2 * ridge * (att - prior_att)
        g[2 + n :] = g_def + 2 * ridge * (dfn - prior_def)
        return f, g

    x0 = np.concatenate([[0.3, 0.2], prior_att, prior_def])
    res = minimize(nll, x0, jac=True, method="L-BFGS-B", options={"maxiter": 2000})
    if not res.success:
        raise RuntimeError(f"rating fit did not converge: {res.message}")
    x = res.x
    return Ratings(
        mu=float(x[0]),
        home_adv=float(x[1]),
        attack={t: float(x[2 + i]) for t, i in idx.items()},
        defence={t: float(x[2 + n + i]) for t, i in idx.items()},
    )
