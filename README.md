# Man Utd relegation tracker (2026-27)

A web page that shows Manchester United's chance of relegation from the Premier League. It shows three numbers side by side:

- **Our model:** team ratings and a Monte Carlo simulation of the rest of the season. This README explains how it works.
- **Opta supercomputer:** values from Opta Analyst, kept in `data/manual/opta_history.csv` with a source link for each row.
- **Kalshi:** the price of the prediction market `KXEPLRELEGATION-27-MUN`.

Made by Kuldeep Singh. An independent fan project, not affiliated with Manchester United, the Premier League, Opta or Kalshi.

The plan is in `docs/PLAN.md`. The full test results are in `reports/backtest.md`.

## How we calculate the probability

The method has four steps. Each update runs all four again with the latest results.

1. Rate every team's attack and defence from past results.
2. Turn two teams' ratings into the chance of each scoreline.
3. Play the rest of the season 20,000 times with random scorelines.
4. Count how often United finish 18th, 19th or 20th.

The idea comes from FiveThirtyEight's soccer model (team ratings and a Poisson match model) and from the Opta supercomputer (simulate the season many times). The numbers in the examples below are from 14 December 2026.

### Step 1: Team ratings

Each team has two numbers: an **attack** rating and a **defence** rating. A higher attack rating means the team scores more. A higher defence rating means the team concedes fewer goals. The expected goals in a match are:

```
home goals  λ_home = exp(μ + h + attack[home] − defence[away])
away goals  λ_away = exp(μ     + attack[away] − defence[home])
```

- `μ` is the base scoring level of the league (fitted: 0.25).
- `h` is home advantage (fitted: 0.19, so a home team scores about 21% more).
- The `exp` keeps the expected goals positive and makes the ratings multiply: an attack rating of +0.1 means about 10% more goals.

**Fitting the ratings.** We choose the ratings that best explain past results. Technically, this is a weighted Poisson regression: we minimise the Poisson negative log-likelihood of all past scores (with L-BFGS-B from scipy):

```
loss = Σ_matches  w · [ (λ_home − y_home · log λ_home) + (λ_away − y_away · log λ_away) ]
     + ridge · Σ_teams [ (attack − prior_attack)² + (defence − prior_defence)² ]
```

Four details make the ratings better than a plain fit:

| Detail | What it does | Why |
|---|---|---|
| **Adjusted goals** `y` | For this season's matches, `y = 0.5 × goals + 0.5 × xG`. Older matches use goals only (no xG in the free data). | Goals have a lot of luck in them. Expected goals (xG) show how good the chances were. |
| **Time decay** `w` | `w = 0.5 ^ (age in days / 180)`. A match from 6 months ago counts half as much as one from yesterday. | Teams change. Recent form matters more, but old results still help. |
| **Data window** | This season plus the 3 seasons before it. | Enough matches for stable ratings. Older matches have almost no weight after the time decay. |
| **Ridge penalty** (20) | Pulls each rating toward a prior value. | Without it, a team with a lucky start gets an extreme rating. |

**Promoted teams.** A team that was not in the Premier League last season has no recent Premier League results. Its prior is the average rating of all promoted teams in their first season, from 2000-01 up to last season (attack −0.22, defence −0.21). Other teams have a prior of 0, the league average.

Example: Arsenal have attack +0.13 and defence +0.21. United have attack +0.05 and defence −0.09. United still score goals, but they concede many more than an average team.

### Step 2: Scoreline probabilities

Goals in a match follow a Poisson distribution with the expected goals from step 1. For Arsenal v Man Utd:

```
λ_Arsenal = exp(0.25 + 0.19 + 0.13 − (−0.09)) = 1.93
λ_United  = exp(0.25        + 0.05 − 0.21   ) = 1.09
P(score 1-0) = Poisson(1 | 1.93) × Poisson(0 | 1.09)
```

**Draw boost.** Two independent Poisson numbers give too few draws: in real football, both teams often play for a draw late in a match. We multiply the chance of every draw scoreline (0-0, 1-1, 2-2, …) by 1.15 and then rescale all scorelines so the total is 1 again. FiveThirtyEight used the same fix.

| Arsenal v Man Utd | Arsenal win | Draw | United win |
|---|---|---|---|
| Plain Poisson | 56.8% | 22.0% | 21.2% |
| With the draw boost | 54.9% | 24.5% | 20.5% |

### Step 3: Simulate the rest of the season

The simulation starts from the real league table today: points (after any points deductions), goal difference and goals scored. Then, for each of the 20,000 simulations:

1. **Add noise to the ratings.** Add a small random number (standard deviation 0.05) to every team's attack and defence. Our ratings are estimates, not facts. Without this noise, the model is too sure of itself.
2. **Play every remaining match** (231 matches; 23 of them are United's). Draw each score at random from the Poisson model of step 2, including the draw boost.
3. **Make the final table.** Add the points, goal difference and goals from the simulated matches. Sort by points, then goal difference, then goals scored, then at random.
4. **Record** each team's final position and points.

All 20,000 seasons run at the same time as numpy arrays. The whole run takes about one second.

### Step 4: Count the outcomes

```
P(United relegated) = (number of simulations where United finish 18th, 19th or 20th) / 20,000
```

The same simulations give the other numbers on the page:

| Number on the page | How we get it from the simulations |
|---|---|
| **Next match: win / draw / lose** | The share of simulations in which United win, draw or lose their next match. |
| **Relegation chance if United win / draw / lose** | Keep only the simulations where United won the next match, then count relegations in that group. Repeat for draw and loss. |
| **How many points are enough?** | Group the simulations by United's final points, and count relegations in each group. On 14 Dec: with 37 points United go down in 64% of simulations, with 39 in 33%, with 41 in 11%. |
| **Expected points and 80% range** | The average of United's final points, and the 10th and 90th percentiles. |
| **The line through the season** | For each day after a match day, we run the full model again with only the results known on that day (10,000 simulations). This shows what the model would have said on that day, not what it knows now. |

### Why our number differs from Opta and Kalshi

The three numbers answer the same question in different ways:

- **Opta** uses its own team ratings, made from betting markets and Opta's player data. Its method is not public.
- **Kalshi** is a market price: 18¢ means traders put the chance at about 18%. Traders can know things that no model sees, such as injuries or a new manager.
- **Our model** uses only results and xG. It does not use betting odds, so it stays independent of the market.

On 14 December, our model says 27.8%, Opta 38.4% and Kalshi 17.5%. A big part of the gap is the two promoted teams. Our model rates Ipswich and Coventry as very weak, so it gives them 86% and 75% chances of relegation. That leaves fewer bottom-three places for United.

## How we know the model works (backtest)

We tested the same method on 24 past seasons (2002-03 to 2025-26). At matchweeks 5, 10, 15, 20, 25, 30 and 35 of each season, we ran the model with only the data known on that day. Then we compared each team's relegation chance with what really happened.

**Score.** We use the Brier score: the average of `(predicted chance − actual outcome)²`, where the outcome is 1 if the team went down and 0 if not. Lower is better. We compare with two simple baselines:

| Model | Brier score |
|---|---|
| Our model | 0.0592 |
| Equal strength (all teams equally good; only the table and fixtures matter) | 0.0657 |
| This season only (ratings from this season's results, no older data) | 0.0705 |

**Choosing the settings.** We tried 76 combinations of the time decay, ridge, promoted-team prior, rating noise and draw boost. The best one is in `config/model.json`. To check that we did not just tune the model to the past, we also ran a **leave-one-season-out** test: we chose the settings on 23 seasons and scored them on the season that was left out. The model then has a Brier score of 0.0609 and beats the equal-strength baseline in 18 of 24 seasons.

**Calibration.** When the model says about 20%, about 20% of those teams really went down. No group of predictions is off by more than 10 percentage points. The weakest group is 30–50%: those teams were given 39% on average, and 48% of them went down. So in that range the model is a little too kind.

**Limits.** Late in the season (matchweeks 30 and 35), the model is slightly worse than the equal-strength baseline. At that point the table matters more than team strength. The model also does not know about injuries, transfers or a new manager until they show in the results.

**Tight seasons.** This season's table is very tight: after 14 games, the gap between 1st and 20th is 23 points. Only 2002-03, 2008-09 and 2010-11 had a smaller gap. The model also beat both baselines on those three seasons.

## Current settings

From `config/model.json`:

| Setting | Value | Meaning |
|---|---|---|
| `half_life_days` | 180 | A match counts half as much after 180 days |
| `ridge` | 20 | How strongly ratings are pulled toward their prior |
| `xg_weight` | 0.5 | Share of xG in the adjusted goals |
| `window_seasons` | 3 | Seasons before this one that the ratings use |
| `promoted_prior_scale` | 1.0 | Promoted teams start at the full promoted-team average |
| `sigma` | 0.05 | Rating noise in each simulation |
| `draw_inflation` | 0.15 | Draw scorelines get 15% more weight |
| `n_sims` | 20,000 | Simulations for today's numbers |

## Run it

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -e .
.venv/bin/pytest -q                          # tests
.venv/bin/python -m relegation.update        # data -> model -> site/data/*.json
.venv/bin/python -m relegation.backtest      # test on past seasons (takes an hour or more)
.venv/bin/python -m relegation.report        # write reports/backtest.md
cd site && python3 -m http.server 8000       # open http://localhost:8000
```

After you change `config/model.json`, run `python -m relegation.update --rebuild-history` so the season line uses the new settings.

## Updates

The GitHub workflow in `.github/workflows/update.yml` runs the update twice a day, at 11:17 and 23:17 UTC. It gets new results, runs the model again, saves the JSON files and publishes the page. A result is on the page by the next run: evening matches the same night, afternoon matches by 23:17 UTC.

To add a new Opta value, add one row to `data/manual/opta_history.csv`: the time (UTC), the sum of United's 18th, 19th and 20th place chances as a fraction, the source URL and a short note.

## Data sources

| Data | Source |
|---|---|
| Fixtures and fast results | Fantasy Premier League API |
| Results, xG and odds since 2000-01 | football-data.co.uk |
| Market price | Kalshi public API |
| Opta values | Opta Analyst page and news articles (added by hand) |

## Layout

- `src/relegation/sources/`: one module per data source
- `src/relegation/ratings.py`: step 1, the team ratings
- `src/relegation/match_model.py`: step 2, scoreline probabilities
- `src/relegation/simulate.py`: step 3, the season simulation
- `src/relegation/forecast.py`: connects steps 1 to 3 for a given date
- `src/relegation/site_data.py`, `backfill.py`, `update.py`: step 4 and the JSON files for the page
- `src/relegation/backtest.py`, `report.py`: the tests on past seasons
- `site/index.html`: the page (plain HTML, CSS and JavaScript, no build step)
