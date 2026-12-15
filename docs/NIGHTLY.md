# Nightly update

A scheduled Claude task follows these steps every day at 23:00 New York time (04:00 UK time). By then every Premier League match of the day has finished. The task works on the `main` branch and pushes to it. Vercel then publishes the page.

Read `CLAUDE.md` first. Its rules apply to every step.

## 1. Set up

```sh
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt -e .
.venv/bin/pytest -q
```

If a test fails, stop. Do not run the update. Go to step 6 and write the failure in the note.

## 2. Look for a new Opta value

1. Read the last row of `data/manual/opta_history.csv` and note its date.
2. Search the news for articles published **after** that date that quote the Opta supercomputer's chance that Manchester United are relegated. Good search terms: "Opta supercomputer Man Utd relegation", "Opta predicted table relegation Manchester United".
3. Use a value only if all of these are true:
   - The article gives a number for United's relegation chance (or for 18th, 19th and 20th separately, which you add up).
   - The article says the number comes from Opta.
   - You can tell which matches the number includes (for example "after matchweek 16").
4. If several articles quote the same Opta update, add one row only. If articles disagree, use the one closest to Opta (theanalyst.com articles first).
5. Add one row per new Opta update:
   - `time`: when the value was published, in UTC, as `YYYY-MM-DDTHH:MM:SSZ`
   - `p_relegated`: a fraction, for example `0.3835` for 38.35%
   - `source`: the article URL
   - `note`: which matches it includes, and the parts if you added them up
6. Most nights there is no new Opta value. That is normal. Do not guess or copy an old value.

Do not fetch theanalyst.com's predictions page or any Opta data feed directly. Use news articles only, until the owner decides otherwise.

## 3. Run the update

```sh
.venv/bin/python -m relegation.update
```

This downloads the results (Fantasy Premier League API, football-data.co.uk) and the Kalshi price. It runs the 20,000 simulations and writes `site/data/latest.json` and `site/data/history.json`. It prints one line with the three numbers.

## 4. Check the result

Compare the new `site/data/latest.json` with the version in git (`git diff site/data/latest.json`). Check:

- **Played games:** `table.played` is United's real number of league games. Check it against the day's results in the news.
- **Big jumps:** if the model's `p_relegated` changed by more than 10 percentage points, a United match or a result of a team near the bottom should explain it. If you cannot explain it, do not push. Write the problem in the note.
- **Kalshi:** if `kalshi.stale` is true, write it in the note. Still push, because the page shows a "stale" label.
- **Next match:** `model.next_match` is United's next fixture. A postponed match can make it wrong; if so, write it in the note.
- **Points deductions:** if the news reports a new points deduction for any Premier League team this season, do **not** edit `config/points_deductions.json`. Write it in the note with a source link, so the owner can add it.

## 5. Run the tests again

```sh
.venv/bin/pytest -q
```

## 6. Write the note

Add one line at the top of the list in `reports/nightly.md`:

```
- 2026-12-15: model 27.8%, Kalshi 17.5%, Opta 38.4% (new: no). United played: none. Notes: none.
```

Put any problem from steps 1 to 5 in "Notes".

## 7. Commit and push

Commit only these files: `data/manual/opta_history.csv`, `site/data/latest.json`, `site/data/history.json` and `reports/nightly.md`.

```sh
git add data/manual/opta_history.csv site/data/latest.json site/data/history.json reports/nightly.md
git commit -m "Nightly update 2026-12-15: model 27.8%, Kalshi 17.5%, Opta 38.4%"
git push origin main
```

If step 1 or step 4 found a problem that blocks the update, commit and push only `reports/nightly.md`, so the owner sees the note.
