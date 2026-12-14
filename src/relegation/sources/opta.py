"""Opta Analyst supercomputer: Man Utd's chance to finish 18th, 19th or 20th.

Automatic fetching of Opta's page is off. Values come from
data/manual/opta_history.csv (one timestamped row per value, with a source link).
parse_html() reads a saved copy of the predictions page, to add a new row.
"""
import re

import pandas as pd

from relegation.paths import MANUAL

PAGE = "https://theanalyst.com/competition/premier-league/predictions"
TEAM_MARK = "Manchester United"


def _cells(row_html: str) -> list[str]:
    return [re.sub(r"<.*?>", "", c, flags=re.S).strip()
            for c in re.findall(r"<t[dh][\s>].*?</t[dh]>", row_html, flags=re.S)]


def parse_html(html: str) -> dict:
    tables = [t for t in re.findall(r"<table.*?</table>", html, flags=re.S)
              if "Chance of finishing 20th" in t and TEAM_MARK in t]
    if not tables:
        raise ValueError("Opta finishing-position table not found")
    rows = re.findall(r"<tr.*?</tr>", tables[0], flags=re.S)
    header = _cells(rows[0])
    team = next(_cells(r) for r in rows if TEAM_MARK in r)
    col = {}
    for i, h in enumerate(header):
        m = re.match(r"(\d+)Chance of finishing", h)
        if m:
            col[int(m.group(1))] = i
        elif h.startswith("pPTS"):
            col["pts"] = i
    p = sum(float(team[col[k]]) for k in (18, 19, 20)) / 100
    return {"p": p, "predicted_points": float(team[col["pts"]])}


def load_manual() -> pd.DataFrame:
    h = pd.read_csv(MANUAL / "opta_history.csv")
    h["time"] = pd.to_datetime(h["time"], utc=True)
    return h.rename(columns={"p_relegated": "p"}).sort_values("time").reset_index(drop=True)
