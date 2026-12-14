# Man Utd Relegation Tracker — Plan

Date: 2026-12-14
Status: draft, waiting for approval

## 1. Goal

Build one web page that answers one question: **what is the chance that Manchester United get relegated from the Premier League in 2026-27?**

The page shows three numbers side by side, and how each number changed during the season:

| Source | What it is | Type |
|---|---|---|
| **Our model** | A stats model that we build (538-style ratings + Monte Carlo) | Independent model |
| **Opta Supercomputer** | Opta Analyst's published predictions | Professional model |
| **Kalshi** | The price of the "Man Utd relegated" market | Real-money market |

The page updates after every Premier League result. It covers Man Utd only. The model simulates all 20 teams because United's fate depends on the other teams, but the page shows only United.

**Non-goals:** no all-team tables, no betting advice, no user accounts, no backend server.

## 2. Data sources (all free, all checked on 2026-12-14)

| Data | Source | Access | Notes |
|---|---|---|---|
| Fixtures, results (fast) | FPL API `fantasy.premierleague.com/api/fixtures/` | JSON, no key | Has rescheduled dates. Use `finished_provisional` to get results within minutes. |
| Results, xG, shots, odds (history) | football-data.co.uk `mmz4281/<season>/E0.csv` | CSV, no key | 2026-27 has xG (`HxG`, `AxG`). Older seasons have no xG. Updates about twice a week. |
| Kalshi price + history | Kalshi API, market `KXEPLRELEGATION-27-MUN` | JSON, no key | Live bid/ask. Daily candlesticks go back to July 2026, so we get the full season history. |
| Opta | `theanalyst.com/competition/premier-league/predictions` | HTML, rendered by JavaScript | Plain HTTP gets 403. A headless browser (Playwright) can read it. No history: we collect from now on. We add older points by hand from dated news articles. |

Values on 2026-12-14: Opta = 38.35% (18th 13.85 + 19th 13.40 + 20th 11.10). Kalshi = 18% (bid 0.17 / ask 0.19).

**Terms of use:** we show Opta's number with a link and credit. We store only the numbers, not their page.

## 3. The model

We take the best part of each reference:

- **From 538:** each team has an attack rating and a defence rating. A Poisson model turns the ratings into scoreline probabilities. The target mixes real goals with xG, so luck has less effect.
- **From Opta:** simulate the rest of the season many times and count the outcomes.
- **Not taken from Opta:** we do not mix betting odds into our model. Kalshi is already on the page, so our number stays independent. We use odds only to *test* the model.

### 3.1 Team ratings

For each match, the expected goals of the home team are:

```
λ_home = exp(μ + home_adv + attack[home] − defence[away])
λ_away = exp(μ            + attack[away] − defence[home])
```

- **Fit:** weighted Poisson maximum likelihood (scipy L-BFGS).
- **Data window:** PL matches of the current season and the 3 seasons before it. For today, that is 2023-24 to 2026-27. For a backtest of 2022-23, it is 2019-20 to 2022-23.
- **Time decay:** weight = `0.5 ^ (age_days / half_life)`. Recent matches count more. The backtest picks `half_life` (candidates: 90, 180, 365 days).
- **Target ("adjusted goals"):** if a match has xG, the target is `0.5 × goals + 0.5 × xG`. If it has no xG, the target is goals.
- **Shrinkage (ridge penalty):** pulls each rating toward a prior. This keeps ratings stable when a team has few matches.
  - Prior for a team with PL history in the window: 0.
  - Prior for a promoted team with no PL history (Coventry, Hull): the average first-season rating of past promoted teams.

### 3.2 Match probabilities

- Independent Poisson goals with `λ_home`, `λ_away`.
- Optional Dixon-Coles correction for low scores (0-0, 1-0, 0-1, 1-1). We keep it only if the backtest shows it helps.

### 3.3 Season simulation (Monte Carlo)

- Start from the real table today, including provisional results.
- Simulate every remaining fixture 20,000 times.
- **Rating uncertainty:** in each simulation, add random noise to every team's ratings, `N(0, σ²)`. Without this, the model is too sure of itself. The backtest picks `σ`.
- **Table order:** points, then goal difference, then goals scored. Apply points deductions from `config/points_deductions.json`.
- **Relegated** = finish 18th, 19th or 20th.

### 3.4 Outputs for each run

- P(United relegated). This is the headline number.
- P(United finishes in each position 1–20).
- Distribution of United's final points.
- **Points target:** P(relegated | United finish on k points), for each k.
- **Next match:** United's chance to win, draw or lose, and P(relegated) for each of the three results. We get these from the same simulations, by splitting them by that match result. No extra runs are needed.

### 3.5 Man City sanction risk

Man City were found guilty on 114 of 115 charges (September 2026). The appeal is open. Kalshi gives City about 46% to be relegated, and that can only come from a sanction. If City go down because of a sanction, they take one of the three places. Then United go down only if they finish in the bottom two of the other 19 teams.

Opta's table seems to ignore this risk (City show 0% for 18th–20th). The model computes both outcomes from the same simulations:

- `p_football`: United finish 18th–20th on the pitch.
- `p_with_city`: `(1 − p_city) × p_football + p_city × P(United in bottom 2 of the other 19)`.

`p_city` is one value in `config/model.json`.

> **Decision needed (D1):** which number is the headline?
> - **Option A (recommended):** headline = `p_football`. It compares directly with Opta. The page shows `p_with_city` below it with a short note.
> - **Option B:** headline = `p_with_city`. It compares directly with Kalshi, which already prices City's risk.
>
> **Decision needed (D2):** where does `p_city` come from?
> - **Option A (recommended):** a manual value in config, with a source link. We change it when news changes.
> - **Option B:** read Kalshi's City price each run. This is automatic, but it makes our number depend on the market.

### 3.6 History for the whole season (backfill)

- **Our model:** for each date in 2026-27 that had a PL match, fit the ratings with only the data before that date. Then run the simulation (10,000 runs). This gives our line from August to today.
- **Kalshi:** download the daily candlesticks. Use the mid price, `(bid + ask) / 2`. Use the last trade only if bid or ask is missing.
- **Opta:** points from dated news articles (for example Sky Sports 38.06%, other reports 39.4%), kept in `data/manual/opta_history.csv` with a source URL for each row. From now on, the scraper adds one point after each run.

## 4. Check the results (backtest)

Before we trust the number, we test the same pipeline on past seasons.

1. For seasons 2022-23 to 2025-26, run the full pipeline at matchweeks 5, 10, 15, 20, 25, 30 and 35. Use only the data known at that time, and the real points deductions of that season.
2. Score the relegation probabilities for all 20 teams against the real outcome:
   - Brier score and log loss.
   - Calibration: when the model says 20%, does it happen about 20% of the time?
3. Compare with two simple baselines:
   - **Equal strength:** every match is 45% home / 27% draw / 28% away.
   - **Current form:** each team keeps its current points per game.
4. **Match check:** compare our match probabilities with the bookmaker closing odds in the CSV files (log loss). The bookmakers will win, but the gap must be small.
5. Use the results to pick `half_life`, the shrinkage strength, `σ`, and whether to keep Dixon-Coles.

**Pass criteria:**
- Our model beats both baselines on Brier score at every checkpoint.
- No calibration bucket is off by more than 10 points (when the bucket has 10 or more cases).
- For today, our number falls in a range that we can explain next to Opta (38%) and Kalshi (18%). If it falls far outside, we find out why before we publish.

The backtest report goes to `reports/backtest.md`.

## 5. The web page

One static file, `site/index.html`. It reads `site/data/latest.json` and `site/data/history.json`. There is no server.

Sections, top to bottom:

1. **Headline:** three big numbers (Our model / Opta / Kalshi), each with the change since United's last match.
2. **Season chart:** three lines from August to today. United's results are markers on the x-axis (W/D/L, score, opponent). Hover shows the values.
3. **Next match:** opponent, date, our W/D/L chances, and "relegation chance if United win / draw / lose".
4. **Points target:** a small chart of P(relegated) for each final points total, with "about X points is safe" marked.
5. **City note:** the `p_with_city` number and a short explanation.
6. **Method and sources:** a short text, links to Opta and Kalshi, and the time of the last update.

The page uses plain HTML, CSS and JavaScript, with one small chart library from a CDN.

## 6. Automatic updates

- A GitHub Actions job runs every 3 hours:
  1. Get the data from FPL, football-data.co.uk, Kalshi and Opta.
  2. If there is a new result, fit the ratings again and run the simulation. If not, update only the Kalshi and Opta numbers.
  3. Write the JSON files, commit them, and publish to GitHub Pages.
- **If a source fails:** keep its last value, mark it "stale" with a timestamp, and continue. One broken source must not stop the update.
- Publishing to GitHub is the last step. It needs your approval because it makes the page public.

## 7. Project layout

```
manutd_relegation/
  docs/PLAN.md
  feature_list.json
  requirements.txt
  config/
    model.json                 # half_life, shrinkage, sigma, n_sims, p_city
    points_deductions.json     # by season and team
    team_names.json            # map FPL / football-data / Kalshi / Opta names to one id
  src/relegation/
    sources/fpl.py
    sources/footballdata.py
    sources/kalshi.py
    sources/opta.py
    ratings.py                 # fit attack/defence ratings
    match_model.py             # scoreline probabilities
    simulate.py                # Monte Carlo season simulation
    table.py                   # league table and tiebreaks
    backfill.py                # season history of our model
    backtest.py                # tests on past seasons
    build_site_data.py         # write latest.json and history.json
    update.py                  # entry point for one full update
  data/
    raw/                       # downloaded files (cache)
    manual/opta_history.csv
  reports/backtest.md
  site/index.html
  site/data/latest.json
  site/data/history.json
  tests/
  .github/workflows/update.yml
```

## 8. Tools

- Python 3.14 in a project `.venv`: numpy, scipy, pandas, requests, playwright, pytest.
- No database. JSON and CSV files are enough.

## 9. Build order

1. Plan and `feature_list.json` (this step).
2. Data sources and team-name mapping.
3. Table logic and Monte Carlo simulation, with tests.
4. Ratings fit and match model.
5. Backtest. Tune the settings. Write `reports/backtest.md`.
6. Today's number and the season backfill. Compare with Opta and Kalshi.
7. Kalshi history and the Opta scraper.
8. The web page.
9. Automatic updates and publishing (needs your approval).

`feature_list.json` lists each feature with the steps that prove it works. A feature changes to `"passes": true` only after we run those steps.
