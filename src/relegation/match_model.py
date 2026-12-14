"""Scoreline and result probabilities from expected goals.

Independent Poisson goals, with the draw scorelines multiplied by
(1 + draw_inflation). Plain Poisson gives too few draws (538 used the same fix).
"""
import numpy as np
from scipy.stats import poisson


def score_matrix(lam_home: float, lam_away: float, draw_inflation: float = 0.0,
                 max_goals: int = 12) -> np.ndarray:
    g = np.arange(max_goals + 1)
    m = np.outer(poisson.pmf(g, lam_home), poisson.pmf(g, lam_away))
    m[np.diag_indices_from(m)] *= 1 + draw_inflation
    return m / m.sum()


def outcome_probs(lam_home: float, lam_away: float, draw_inflation: float = 0.0) -> tuple[float, float, float]:
    m = score_matrix(lam_home, lam_away, draw_inflation)
    return float(np.tril(m, -1).sum()), float(np.trace(m)), float(np.triu(m, 1).sum())
