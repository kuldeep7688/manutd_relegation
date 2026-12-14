"""Monte Carlo simulation of the rest of the season."""
from dataclasses import dataclass

import numpy as np

from relegation.ratings import Ratings
from relegation.table import rank_positions

RELEGATION_PLACES = 3


@dataclass
class SimResult:
    teams: list[str]
    fixtures: list[tuple[str, str]]
    positions: np.ndarray  # (n_sims, n_teams), 1 = top
    points: np.ndarray  # (n_sims, n_teams), final points
    home_goals: np.ndarray  # (n_sims, n_fixtures)
    away_goals: np.ndarray

    def _col(self, team: str) -> int:
        return self.teams.index(team)

    def relegated(self, team: str) -> np.ndarray:
        n = len(self.teams)
        return self.positions[:, self._col(team)] > n - RELEGATION_PLACES

    def p_relegated(self, team: str) -> float:
        return float(self.relegated(team).mean())

    def position_probs(self, team: str) -> np.ndarray:
        """Probability of each finishing position, index 0 = 1st."""
        pos = self.positions[:, self._col(team)]
        return np.bincount(pos - 1, minlength=len(self.teams)) / len(pos)

    def points_distribution(self, team: str) -> dict[int, float]:
        pts = self.points[:, self._col(team)]
        values, counts = np.unique(pts, return_counts=True)
        return {int(v): c / len(pts) for v, c in zip(values, counts)}

    def p_relegated_by_points(self, team: str) -> dict[int, tuple[float, int]]:
        """For each final points total: (P(relegated), number of simulations)."""
        pts = self.points[:, self._col(team)]
        rel = self.relegated(team)
        out = {}
        for k in np.unique(pts):
            sel = pts == k
            out[int(k)] = (float(rel[sel].mean()), int(sel.sum()))
        return out

    def what_if(self, team: str, fixture_index: int) -> dict[str, dict[str, float]]:
        """Split the simulations by the result of one fixture of `team`."""
        home, away = self.fixtures[fixture_index]
        if team not in (home, away):
            raise ValueError(f"{team} does not play fixture {fixture_index}")
        gf = self.home_goals[:, fixture_index] if team == home else self.away_goals[:, fixture_index]
        ga = self.away_goals[:, fixture_index] if team == home else self.home_goals[:, fixture_index]
        rel = self.relegated(team)
        out = {}
        for name, sel in (("win", gf > ga), ("draw", gf == ga), ("loss", gf < ga)):
            out[name] = {
                "p": float(sel.mean()),
                "p_relegated": float(rel[sel].mean()) if sel.any() else float("nan"),
            }
        return out


def _sample_scores(rng, lam_h, lam_a, draw_inflation):
    """Sample scorelines; rejection sampling gives draws the extra weight.

    Draws are always kept. Other scores are kept with probability
    1 / (1 + draw_inflation) and sampled again if rejected.
    """
    hg = rng.poisson(lam_h)
    ag = rng.poisson(lam_a)
    if draw_inflation > 0:
        keep = 1.0 / (1.0 + draw_inflation)
        redo = (hg != ag) & (rng.random(hg.shape) > keep)
        for _ in range(200):
            if not redo.any():
                break
            hg[redo] = rng.poisson(lam_h[redo])
            ag[redo] = rng.poisson(lam_a[redo])
            redo[redo] = (hg[redo] != ag[redo]) & (rng.random(int(redo.sum())) > keep)
    return hg.astype(np.int16), ag.astype(np.int16)


def simulate_season(
    table: dict[str, dict[str, int]],
    fixtures: list[tuple[str, str]],
    ratings: Ratings,
    sigma: float,
    n_sims: int,
    seed: int | None = None,
    draw_inflation: float = 0.0,
) -> SimResult:
    """Simulate the remaining fixtures n_sims times.

    table: current pts (after deductions), gd and gf for every team.
    sigma: standard deviation of the noise added to each attack and defence
    rating in each simulation, so that the model is not too sure of the ratings.
    draw_inflation: draw scorelines get weight (1 + draw_inflation), as in
    match_model.score_matrix.
    """
    rng = np.random.default_rng(seed)
    teams = list(table)
    idx = {t: i for i, t in enumerate(teams)}
    n_teams, n_fix = len(teams), len(fixtures)

    att = np.array([ratings.attack[t] for t in teams])
    dfn = np.array([ratings.defence[t] for t in teams])
    att_s = att + rng.normal(0, sigma, (n_sims, n_teams))
    dfn_s = dfn + rng.normal(0, sigma, (n_sims, n_teams))

    hi = np.array([idx[h] for h, _ in fixtures], dtype=int)
    ai = np.array([idx[a] for _, a in fixtures], dtype=int)
    lam_h = np.exp(ratings.mu + ratings.home_adv + att_s[:, hi] - dfn_s[:, ai])
    lam_a = np.exp(ratings.mu + att_s[:, ai] - dfn_s[:, hi])
    hg, ag = _sample_scores(rng, lam_h, lam_a, draw_inflation)

    # Incidence matrices: which team is home / away in each fixture.
    H = np.zeros((n_fix, n_teams))
    A = np.zeros((n_fix, n_teams))
    H[np.arange(n_fix), hi] = 1
    A[np.arange(n_fix), ai] = 1

    hp = 3 * (hg > ag) + (hg == ag)
    ap = 3 * (ag > hg) + (hg == ag)
    base = lambda key: np.array([table[t][key] for t in teams])  # noqa: E731
    points = base("pts") + hp @ H + ap @ A
    gd = base("gd") + (hg - ag) @ H + (ag - hg) @ A
    gf = base("gf") + hg @ H + ag @ A

    positions = rank_positions(points, gd, gf, rng)
    return SimResult(teams, list(fixtures), positions, points.astype(int), hg, ag)
