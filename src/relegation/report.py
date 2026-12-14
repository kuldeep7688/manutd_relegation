"""Write reports/backtest.md from the backtest CSV files and today's latest.json.

Run: python -m relegation.report
"""
import json

import numpy as np
import pandas as pd

from relegation.backtest import (GRID, MATCHWEEKS, TEST_SEASONS, TIGHT_SEASONS, brier, calibration_table,
                                 leave_one_season_out, load_results, log_loss, parse_model_name,
                                 summarise)
from relegation.paths import REPORTS, SITE_DATA

BASELINES = {"baseline_equal": "Equal strength", "baseline_current_form": "This season only"}


def _fmt_season(s: str) -> str:
    return f"20{s[:2]}-{s[2:]}"


def _md(df: pd.DataFrame, floatfmt: str = "{:.4f}") -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)]
    for row in df.itertuples(index=False):
        cells = [floatfmt.format(v) if isinstance(v, float) else str(v) for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def _score(d: pd.DataFrame) -> tuple[float, float]:
    return brier(d.p.to_numpy(), d.y.to_numpy()), log_loss(d.p.to_numpy(), d.y.to_numpy())


def _ordinal(n: int) -> str:
    return f"{n}{'th' if 10 < n % 100 < 14 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def build(rel: pd.DataFrame, matches: pd.DataFrame, latest: dict | None) -> str:
    summary = summarise(rel)
    grid_summary = summary[summary.index.str.startswith("hl")]
    best = grid_summary.index[0]
    chosen = parse_model_name(best)
    out = ["# Backtest report", ""]
    out += [f"Seasons tested: {_fmt_season(TEST_SEASONS[0])} to {_fmt_season(TEST_SEASONS[-1])} "
            f"({len(TEST_SEASONS)} seasons). Checkpoints: after matchweeks {', '.join(map(str, MATCHWEEKS))}. "
            "Each checkpoint uses only the matches and points deductions known at that date. "
            "We score the relegation chance of all 20 teams against what really happened.", ""]
    out += [f"Main grid: {', '.join(f'{k} {v}' for k, v in GRID.items())}, plus a second run around "
            f"the edges of the first. {len(grid_summary)} settings in total.", ""]

    # 1. chosen settings
    out += ["## 1. Chosen settings", ""]
    out += [f"Lowest Brier score over all seasons and checkpoints: `{best}`", ""]
    out += ["```json", json.dumps(chosen, indent=2), "```", ""]
    out += ["The 10 best settings, to show how flat the top of the grid is:", ""]
    out += [_md(grid_summary.head(10).reset_index().rename(columns={"index": "model"})), ""]

    # 2. overall vs baselines
    rows = [("Our model (chosen settings)", *_score(rel[rel.model == best]))]
    rows += [(name, *_score(rel[rel.model == key])) for key, name in BASELINES.items()]
    out += ["## 2. Our model against simple baselines", ""]
    out += ["- **Equal strength:** every team is equally good; only the table and the fixtures matter.",
            "- **This season only:** ratings from this season's results, no older data, no prior.", ""]
    out += [_md(pd.DataFrame(rows, columns=["model", "brier", "log_loss"])), ""]

    # 3. out of sample
    loso = leave_one_season_out(rel)
    eq = rel[rel.model == "baseline_equal"]
    loso["equal_brier"] = [brier(eq[eq.season == s].p.to_numpy(), eq[eq.season == s].y.to_numpy())
                           for s in loso.season]
    held = pd.concat([rel[(rel.season == r.season) & (rel.model == r.model)] for r in loso.itertuples()])
    out += ["## 3. Out-of-sample check (leave one season out)", ""]
    out += ["For each season, the settings are picked on the *other* seasons only, then scored on the "
            "held-out season. This is the honest score: the settings never saw the season they are scored on.", ""]
    oos_b, eq_b = _score(held)[0], _score(eq)[0]
    out += [f"**Out-of-sample Brier: {oos_b:.4f}** against {eq_b:.4f} for equal strength "
            f"({100 * (1 - oos_b / eq_b):.1f}% better). Our model is better in "
            f"{int((loso.brier < loso.equal_brier).sum())} of {len(loso)} seasons.", ""]
    show = loso.assign(season=loso.season.map(_fmt_season))[["season", "model", "brier", "equal_brier"]]
    out += [_md(show), ""]

    # 4. by matchweek
    sel = rel[rel.model.isin([best, *BASELINES])]
    by_mw = sel.groupby(["mw", "model"]).apply(lambda d: brier(d.p.to_numpy(), d.y.to_numpy()),
                                               include_groups=False).unstack()
    by_mw = by_mw.rename(columns={best: "our_model", **BASELINES}).reset_index()
    by_mw["mw"] = by_mw["mw"].astype(str)
    out += ["## 4. Brier score by checkpoint (lower is better)", ""]
    out += [_md(by_mw), ""]

    # 5. calibration
    d = rel[rel.model == best]
    cal = calibration_table(d.p.to_numpy(), d.y.to_numpy())
    cal["bucket"] = cal["bucket"].astype(str)
    cal["gap"] = cal["observed"] - cal["predicted"]
    out += ["## 5. Calibration (chosen settings)", ""]
    out += ["When the model says X%, how often did the team really go down?", ""]
    out += [_md(cal.fillna(np.nan), floatfmt="{:.3f}"), ""]
    big = cal[(cal.n >= 10) & (cal.gap.abs() > 0.10)]
    out += [("No bucket with 10 or more cases is off by more than 10 points." if big.empty else
             f"Buckets off by more than 10 points: {', '.join(big.bucket)}."), ""]

    # 6. tight seasons
    tight = rel[rel.season.isin(TIGHT_SEASONS)]
    trows = [("Our model (chosen settings)", *_score(tight[tight.model == best]))]
    trows += [(name, *_score(tight[tight.model == key])) for key, name in BASELINES.items()]
    out += ["## 6. Tight seasons", ""]
    t = (latest or {}).get("tightness")
    if t:
        tighter = [_fmt_season(r["season"]) for r in t["seasons"] if r["spread"] < t["current"]["spread"]]
        out += [f"After {t['games']} games, 2026-27 has a gap of {t['current']['spread']} points between 1st and "
                f"20th: the {_ordinal(t['rank_spread'])} smallest of {t['n_seasons']} seasons since 2000-01 "
                f"(by the standard deviation of points it is {_ordinal(t['rank_std'])}). "
                f"Seasons with a smaller gap: {', '.join(tighter)}.", ""]
    out += [f"Scores on the tight test seasons ({', '.join(map(_fmt_season, TIGHT_SEASONS))}) only:", ""]
    out += [_md(pd.DataFrame(trows, columns=["model", "brier", "log_loss"])), ""]

    # 7. match check
    key = f"hl{chosen['half_life_days']}_r{chosen['ridge']}_p{chosen['promoted_prior_scale']}_d{chosen['draw_inflation']}"
    mm = matches[(matches.model == key) & matches.market.notna()]
    out += ["## 7. Match check against bookmaker odds", ""]
    out += [f"The next 10 matches after each checkpoint ({len(mm)} matches with odds). "
            "Log loss of the real result (lower is better):", ""]
    out += [_md(pd.DataFrame([("Our model", float(-np.log(mm.ours).mean())),
                              ("Bookmaker odds (margin removed)", float(-np.log(mm.market).mean()))],
                             columns=["source", "log_loss"])), ""]
    out += [f"Draws: the model predicts {mm.ours_draw.mean():.1%}; the real rate was {mm.is_draw.mean():.1%}.", ""]

    # 8. pass criteria
    beats = all(by_mw.our_model < by_mw[list(BASELINES.values())].min(axis=1))
    out += ["## 8. Pass criteria from the plan", ""]
    out += [f"- Beats both baselines at every checkpoint: **{'yes' if beats else 'no'}**"]
    losing = by_mw[by_mw.our_model >= by_mw[list(BASELINES.values())].min(axis=1)].mw.tolist()
    if losing:
        out += [f"  - Not better at matchweek(s) {', '.join(losing)}."]
    out += [f"- No calibration bucket (10+ cases) off by more than 10 points: **{'yes' if big.empty else 'no'}**", ""]

    # 9. today
    if latest:
        out += ["## 9. Today's number next to Opta and Kalshi", ""]
        m, k, o = latest["model"]["p_relegated"], latest["kalshi"]["p"], latest["opta"]["p"]
        out += [f"Updated {latest['updated'][:16].replace('T', ' ')} UTC. "
                f"Our model **{m:.1%}**, Opta **{o:.1%}**, Kalshi **{k:.1%}**.", ""]
    return "\n".join(out) + "\n"


def main():
    rel, matches = load_results()
    latest_path = SITE_DATA / "latest.json"
    latest = json.loads(latest_path.read_text()) if latest_path.exists() else None
    (REPORTS / "backtest.md").write_text(build(rel, matches, latest))
    print("wrote", REPORTS / "backtest.md")


if __name__ == "__main__":
    main()
