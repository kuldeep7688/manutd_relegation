"""Fixtures and fast results from the Fantasy Premier League API."""
import json

import pandas as pd

from relegation.sources.http import fetch
from relegation.teams import team_id

FIXTURES_URL = "https://fantasy.premierleague.com/api/fixtures/"
TEAMS_URL = "https://fantasy.premierleague.com/api/bootstrap-static/"


def parse(teams: list[dict], fixtures: list[dict]) -> pd.DataFrame:
    ids = {t["id"]: team_id(t["name"]) for t in teams}
    rows = []
    for f in fixtures:
        # finished_provisional turns true minutes after full time;
        # finished waits for the FPL bonus points to be confirmed.
        played = bool(f["finished"] or f["finished_provisional"])
        rows.append(
            {
                "fpl_id": f["id"],
                "event": f["event"],
                "kickoff": pd.to_datetime(f["kickoff_time"], utc=True),
                "home": ids[f["team_h"]],
                "away": ids[f["team_a"]],
                "hg": f["team_h_score"] if played else None,
                "ag": f["team_a_score"] if played else None,
                "played": played,
            }
        )
    df = pd.DataFrame(rows)
    df["hg"] = df["hg"].astype("Int64")
    df["ag"] = df["ag"].astype("Int64")
    return df


def load(max_age_hours: float = 0.5) -> pd.DataFrame:
    fixtures = json.loads(fetch(FIXTURES_URL, "fpl_fixtures.json", max_age_hours).read_text())
    boot = json.loads(fetch(TEAMS_URL, "fpl_bootstrap.json", 24).read_text())
    return parse(boot["teams"], fixtures)
