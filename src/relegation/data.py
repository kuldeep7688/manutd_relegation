"""Combine the sources into match lists that the model uses."""
import json
from collections import defaultdict

import pandas as pd

from relegation.paths import CONFIG
from relegation.sources import footballdata, fpl

CURRENT = footballdata.CURRENT_SEASON
# 2000-01 onwards: the window needs 3 seasons, and the promoted-team prior uses all of them.
ALL_SEASONS = [f"{y:02d}{y + 1:02d}" for y in range(0, 27)]


def deductions(season: str, asof: pd.Timestamp | None = None) -> dict[str, int]:
    """Points deducted per team, counting only announcements on or before asof."""
    total: dict[str, int] = defaultdict(int)
    for d in json.loads((CONFIG / "points_deductions.json").read_text()):
        if d["season"] == season and (asof is None or pd.Timestamp(d["date"]) <= asof):
            total[d["team"]] += d["points"]
    return {t: p for t, p in total.items() if p}


def merge_current(fd: pd.DataFrame, fixtures: pd.DataFrame, season: str):
    """Return (played, remaining) for the current season.

    football-data.co.uk is the main record (it has xG and odds). FPL adds the
    results that the CSV does not have yet, and gives the remaining fixtures.
    """
    fd = fd[fd.season == season]
    known = set(zip(fd.home, fd.away))
    extra = fixtures[fixtures.played & ~fixtures.apply(lambda r: (r.home, r.away) in known, axis=1)]
    extra = pd.DataFrame(
        {
            "season": season,
            "date": extra.kickoff.dt.tz_convert(None).dt.normalize(),
            "home": extra.home,
            "away": extra.away,
            "hg": extra.hg.astype(int),
            "ag": extra.ag.astype(int),
        }
    )
    played = pd.concat([fd, extra], ignore_index=True).sort_values("date", kind="stable")
    remaining = fixtures[~fixtures.played][["home", "away", "kickoff"]].reset_index(drop=True)
    return played.reset_index(drop=True), remaining


def load_all():
    """All PL matches since 2000-01, plus the remaining 2026-27 fixtures."""
    fd = footballdata.load_seasons(ALL_SEASONS)
    played_now, remaining = merge_current(fd, fpl.load(), CURRENT)
    history = pd.concat([fd[fd.season != CURRENT], played_now], ignore_index=True)
    return history, remaining
