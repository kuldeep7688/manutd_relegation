import numpy as np
from relegation.table import league_table, rank_positions


def test_points_and_goal_difference():
    rows = league_table([("A", "B", 2, 0), ("B", "C", 1, 1)], teams=["A", "B", "C"])
    by = {r["team"]: r for r in rows}
    assert (by["A"]["pts"], by["A"]["gd"]) == (3, 2)
    assert (by["B"]["pts"], by["B"]["gd"], by["B"]["played"]) == (1, -2, 2)
    assert by["C"]["pts"] == 1
    assert [r["team"] for r in rows] == ["A", "C", "B"]
    assert [r["pos"] for r in rows] == [1, 2, 3]


def test_goals_scored_breaks_tie_on_points_and_gd():
    # A and B both 3 pts, +1 GD; B scored more
    rows = league_table([("A", "C", 1, 0), ("B", "C", 3, 2)], teams=["A", "B", "C"])
    assert [r["team"] for r in rows][:2] == ["B", "A"]


def test_team_without_matches_is_listed():
    rows = league_table([("A", "B", 0, 0)], teams=["A", "B", "C"])
    assert {r["team"] for r in rows} == {"A", "B", "C"}


def test_points_deduction_changes_order():
    rows = league_table([("A", "B", 1, 0)], teams=["A", "B"], deductions={"A": 4})
    by = {r["team"]: r for r in rows}
    assert by["A"]["pts"] == -1
    assert rows[0]["team"] == "B"


def test_rank_positions_uses_points_then_gd_then_gf():
    points = np.array([[10, 10, 10, 5]])
    gd = np.array([[3, 5, 5, 0]])
    gf = np.array([[9, 7, 8, 1]])
    pos = rank_positions(points, gd, gf, rng=np.random.default_rng(0))
    assert pos.tolist() == [[3, 2, 1, 4]]


def test_rank_positions_full_tie_is_random_but_complete():
    n = 2000
    z = np.zeros((n, 2), dtype=int)
    pos = rank_positions(z, z, z, rng=np.random.default_rng(1))
    assert set(map(tuple, pos.tolist())) == {(1, 2), (2, 1)}
    assert 0.45 < (pos[:, 0] == 1).mean() < 0.55
