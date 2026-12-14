"""Results, xG and closing odds from football-data.co.uk (E0 = Premier League)."""
from pathlib import Path

import numpy as np
import pandas as pd

from relegation.sources.http import fetch
from relegation.teams import team_id

URL = "https://www.football-data.co.uk/mmz4281/{season}/E0.csv"
CURRENT_SEASON = "2627"


def parse(path: Path, season: str) -> pd.DataFrame:
    raw = pd.read_csv(path, encoding="utf-8-sig", encoding_errors="replace")
    raw = raw.dropna(subset=["HomeTeam", "AwayTeam", "FTHG", "FTAG"])
    odds = raw[["AvgCH", "AvgCD", "AvgCA"]].astype(float).to_numpy()
    inv = 1.0 / odds
    probs = inv / inv.sum(axis=1, keepdims=True)  # remove the bookmaker margin
    return pd.DataFrame(
        {
            "season": season,
            "date": pd.to_datetime(raw["Date"], dayfirst=True),
            "home": raw["HomeTeam"].map(team_id),
            "away": raw["AwayTeam"].map(team_id),
            "hg": raw["FTHG"].astype(int),
            "ag": raw["FTAG"].astype(int),
            "hxg": raw["HxG"].astype(float) if "HxG" in raw else np.nan,
            "axg": raw["AxG"].astype(float) if "AxG" in raw else np.nan,
            "p_home": probs[:, 0],
            "p_draw": probs[:, 1],
            "p_away": probs[:, 2],
        }
    ).reset_index(drop=True)


def load_season(season: str) -> pd.DataFrame:
    max_age = 6 if season == CURRENT_SEASON else None
    path = fetch(URL.format(season=season), f"E0_{season}.csv", max_age_hours=max_age)
    return parse(path, season)


def load_seasons(seasons: list[str]) -> pd.DataFrame:
    return pd.concat([load_season(s) for s in seasons], ignore_index=True)
