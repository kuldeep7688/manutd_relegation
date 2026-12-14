"""Scoreline and result probabilities from expected goals (independent Poisson)."""
import numpy as np
from scipy.stats import poisson


def score_matrix(lam_home: float, lam_away: float, max_goals: int = 12) -> np.ndarray:
    g = np.arange(max_goals + 1)
    m = np.outer(poisson.pmf(g, lam_home), poisson.pmf(g, lam_away))
    return m / m.sum()


def outcome_probs(lam_home: float, lam_away: float) -> tuple[float, float, float]:
    m = score_matrix(lam_home, lam_away)
    return float(np.tril(m, -1).sum()), float(np.trace(m)), float(np.triu(m, 1).sum())
