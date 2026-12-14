# Backtest report

Seasons tested: 2002-03 to 2025-26 (24 seasons). Checkpoints: after matchweeks 5, 10, 15, 20, 25, 30, 35. Each checkpoint uses only the matches and points deductions known at that date. We score the relegation chance of all 20 teams against what really happened.

Main grid: half_life_days [90, 180, 365], ridge [5.0, 10.0, 20.0], promoted_prior_scale [0.0, 0.5, 1.0], sigma [0.1, 0.15], draw_inflation [0.15], plus a second run around the edges of the first. 76 settings in total.

## 1. Chosen settings

Lowest Brier score over all seasons and checkpoints: `hl180_r20.0_p1.0_s0.05_d0.15`

```json
{
  "half_life_days": 180,
  "ridge": 20.0,
  "promoted_prior_scale": 1.0,
  "sigma": 0.05,
  "draw_inflation": 0.15
}
```

The 10 best settings, to show how flat the top of the grid is:

| model | brier | log_loss |
|---|---|---|
| hl180_r20.0_p1.0_s0.05_d0.15 | 0.0592 | 0.1830 |
| hl365_r20.0_p1.0_s0.05_d0.15 | 0.0592 | 0.1830 |
| hl365_r20.0_p1.0_s0.05_d0.05 | 0.0592 | 0.1830 |
| hl180_r20.0_p1.0_s0.1_d0.15 | 0.0592 | 0.1837 |
| hl365_r20.0_p1.0_s0.1_d0.05 | 0.0592 | 0.1839 |
| hl365_r20.0_p1.0_s0.1_d0.15 | 0.0592 | 0.1839 |
| hl180_r20.0_p1.0_s0.05_d0.05 | 0.0592 | 0.1831 |
| hl180_r20.0_p1.0_s0.1_d0.05 | 0.0593 | 0.1839 |
| hl365_r40.0_p1.0_s0.05_d0.15 | 0.0594 | 0.1840 |
| hl180_r10.0_p1.0_s0.15_d0.15 | 0.0594 | 0.1844 |

## 2. Our model against simple baselines

- **Equal strength:** every team is equally good; only the table and the fixtures matter.
- **This season only:** ratings from this season's results, no older data, no prior.

| model | brier | log_loss |
|---|---|---|
| Our model (chosen settings) | 0.0592 | 0.1830 |
| Equal strength | 0.0657 | 0.2082 |
| This season only | 0.0705 | 0.2357 |

## 3. Out-of-sample check (leave one season out)

For each season, the settings are picked on the *other* seasons only, then scored on the held-out season. This is the honest score: the settings never saw the season they are scored on.

**Out-of-sample Brier: 0.0609** against 0.0657 for equal strength (7.4% better). Our model is better in 18 of 24 seasons.

| season | model | brier | equal_brier |
|---|---|---|---|
| 2002-03 | hl365_r20.0_p1.0_s0.1_d0.05 | 0.0447 | 0.0467 |
| 2003-04 | hl365_r20.0_p1.0_s0.1_d0.05 | 0.0392 | 0.0506 |
| 2004-05 | hl365_r20.0_p1.0_s0.05_d0.15 | 0.0767 | 0.0713 |
| 2005-06 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0504 | 0.0578 |
| 2006-07 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0539 | 0.0717 |
| 2007-08 | hl365_r20.0_p1.0_s0.05_d0.15 | 0.0956 | 0.0987 |
| 2008-09 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0724 | 0.0761 |
| 2009-10 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0530 | 0.0603 |
| 2010-11 | hl365_r20.0_p1.0_s0.05_d0.15 | 0.1183 | 0.1150 |
| 2011-12 | hl365_r20.0_p1.0_s0.05_d0.05 | 0.0902 | 0.0677 |
| 2012-13 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0558 | 0.0538 |
| 2013-14 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0902 | 0.0907 |
| 2014-15 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0681 | 0.0812 |
| 2015-16 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0536 | 0.0635 |
| 2016-17 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0493 | 0.0669 |
| 2017-18 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.1020 | 0.0880 |
| 2018-19 | hl180_r20.0_p1.0_s0.1_d0.15 | 0.0230 | 0.0514 |
| 2019-20 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0733 | 0.0735 |
| 2020-21 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0107 | 0.0273 |
| 2021-22 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0454 | 0.0588 |
| 2022-23 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.1248 | 0.0888 |
| 2023-24 | hl365_r20.0_p1.0_s0.1_d0.05 | 0.0121 | 0.0342 |
| 2024-25 | hl365_r20.0_p0.5_s0.1_d0.15 | 0.0297 | 0.0449 |
| 2025-26 | hl180_r20.0_p1.0_s0.05_d0.15 | 0.0289 | 0.0385 |

## 4. Brier score by checkpoint (lower is better)

| mw | This season only | Equal strength | our_model |
|---|---|---|---|
| 5 | 0.1184 | 0.1026 | 0.0841 |
| 10 | 0.0941 | 0.0890 | 0.0749 |
| 15 | 0.0798 | 0.0761 | 0.0671 |
| 20 | 0.0680 | 0.0655 | 0.0623 |
| 25 | 0.0581 | 0.0574 | 0.0556 |
| 30 | 0.0481 | 0.0444 | 0.0446 |
| 35 | 0.0269 | 0.0251 | 0.0256 |

## 5. Calibration (chosen settings)

When the model says X%, how often did the team really go down?

| bucket | n | predicted | observed | gap |
|---|---|---|---|---|
| [0.0, 0.05) | 2101 | 0.005 | 0.001 | -0.004 |
| [0.05, 0.15) | 355 | 0.093 | 0.096 | 0.003 |
| [0.15, 0.3) | 278 | 0.212 | 0.216 | 0.004 |
| [0.3, 0.5) | 207 | 0.388 | 0.478 | 0.090 |
| [0.5, 0.7) | 178 | 0.594 | 0.545 | -0.050 |
| [0.7, 0.85) | 90 | 0.780 | 0.800 | 0.020 |
| [0.85, 0.95) | 54 | 0.902 | 0.833 | -0.068 |
| [0.95, 1.0) | 97 | 0.989 | 0.979 | -0.010 |

No bucket with 10 or more cases is off by more than 10 points.

## 6. Tight seasons

After 14 games, 2026-27 has a gap of 23 points between 1st and 20th: the 4th smallest of 27 seasons since 2000-01 (by the standard deviation of points it is 3rd). Seasons with a smaller gap: 2002-03, 2008-09, 2010-11.

Scores on the tight test seasons (2002-03, 2008-09, 2010-11) only:

| model | brier | log_loss |
|---|---|---|
| Our model (chosen settings) | 0.0751 | 0.2313 |
| Equal strength | 0.0793 | 0.2544 |
| This season only | 0.0788 | 0.2794 |

## 7. Match check against bookmaker odds

The next 10 matches after each checkpoint (2118 matches with odds). Log loss of the real result (lower is better):

| source | log_loss |
|---|---|
| Our model | 0.9900 |
| Bookmaker odds (margin removed) | 0.9648 |

Draws: the model predicts 27.1%; the real rate was 22.9%.

## 8. Pass criteria from the plan

- Beats both baselines at every checkpoint: **no**
  - Not better at matchweek(s) 30, 35.
- No calibration bucket (10+ cases) off by more than 10 points: **yes**

## 9. Today's number next to Opta and Kalshi

Updated 2026-12-14 06:30 UTC. Our model **27.8%**, Opta **38.4%**, Kalshi **17.5%**.

