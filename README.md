# Man Utd relegation tracker (2026-27)

A web page that shows Manchester United's chance of relegation from the Premier League, from three sources, updated after every match:

- **Our model:** attack and defence ratings (FiveThirtyEight style) and a Monte Carlo simulation of the rest of the season.
- **Opta supercomputer:** values from Opta Analyst, kept in `data/manual/opta_history.csv` with a source link for each row.
- **Kalshi:** the price of the market `KXEPLRELEGATION-27-MUN`.

The plan is in `docs/PLAN.md`. The backtest report is in `reports/backtest.md`.

## Run it

```sh
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt -e .
.venv/bin/pytest -q                          # tests
.venv/bin/python -m relegation.update        # data -> model -> site/data/*.json
.venv/bin/python -m relegation.backtest --write-config   # test on past seasons, save best settings
.venv/bin/python -m relegation.report        # write reports/backtest.md
cd site && python3 -m http.server 8000       # open http://localhost:8000
```

After you change `config/model.json`, run `python -m relegation.update --rebuild-history` so the season line uses the new settings.

## Add a new Opta value

Add one row to `data/manual/opta_history.csv`: time (UTC), the sum of United's 18th, 19th and 20th chances as a fraction, the source URL and a short note.

## Data sources

| Data | Source |
|---|---|
| Fixtures and fast results | Fantasy Premier League API |
| Results, xG, odds since 2000-01 | football-data.co.uk |
| Market price | Kalshi public API |
| Opta values | Opta Analyst page and news articles (manual) |

## Layout

- `src/relegation/sources/`: one module per data source
- `src/relegation/ratings.py`, `match_model.py`, `simulate.py`, `forecast.py`: the model
- `src/relegation/backtest.py`, `report.py`: tests on past seasons
- `src/relegation/backfill.py`, `site_data.py`, `update.py`: the JSON files for the page
- `site/index.html`: the page (plain HTML, CSS and JavaScript, no build step)
