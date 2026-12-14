import numpy as np
import pandas as pd

from relegation.data import deductions, merge_current


def _fd(rows):
    return pd.DataFrame(
        [dict(season="2627", date=pd.Timestamp(d), home=h, away=a, hg=hg, ag=ag, hxg=1.0, axg=1.0,
              p_home=0.4, p_draw=0.3, p_away=0.3) for d, h, a, hg, ag in rows]
    )


def _fpl(rows):
    return pd.DataFrame(
        [dict(fpl_id=i, event=1, kickoff=pd.Timestamp(d, tz="UTC") if d else pd.NaT, home=h, away=a,
              hg=hg, ag=ag, played=hg is not None) for i, (d, h, a, hg, ag) in enumerate(rows)]
    ).astype({"hg": "Int64", "ag": "Int64"})


def test_merge_adds_fpl_results_missing_from_csv_without_xg():
    fd = _fd([("2026-08-21", "ARS", "COV", 3, 0)])
    fp = _fpl([("2026-08-21T19:00", "ARS", "COV", 3, 0), ("2026-12-13T16:30", "COV", "MUN", 1, 2),
               ("2026-12-20T15:00", "MUN", "ARS", None, None)])
    played, remaining = merge_current(fd, fp, season="2627")
    assert len(played) == 2
    new = played[played.home == "COV"].iloc[0]
    assert (new.hg, new.ag) == (1, 2) and np.isnan(new.hxg)
    assert new.date == pd.Timestamp("2026-12-13")
    assert list(zip(remaining.home, remaining.away)) == [("MUN", "ARS")]


def test_deductions_count_only_announcements_up_to_the_date():
    assert deductions("2324") == {"EVE": 8, "NFO": 4}
    assert deductions("2324", asof=pd.Timestamp("2023-12-01")) == {"EVE": 10}
    assert deductions("2324", asof=pd.Timestamp("2024-03-01")) == {"EVE": 6}
    assert deductions("2627") == {}
