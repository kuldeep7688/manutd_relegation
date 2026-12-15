# Nightly update log

Newest first. The nightly Claude task adds one line per run (see `docs/NIGHTLY.md`).


- 2026-12-15: update NOT run (model, Kalshi: unchanged from last push), Opta 38.35% (new: no). United played: unknown. Notes: blocked, football-data.co.uk returned HTTP 403 from the session's network proxy (host not allowed), so relegation.update failed and no site data was changed. Owner needs to allow that host for the environment. Tests: 60 passed. Opta search found no value newer than the 2026-12-14 row (articles quote 38.35% or 39.1%, same update).
- 2026-12-15: model not updated, Kalshi not updated, Opta 38.4% (last value, from 2026-12-14; new: no). United played: unknown. Notes: update blocked. Fetching football-data.co.uk failed with a 403 from the agent proxy (this session's network settings don't allow that host), so no simulation ran and site data is unchanged. Tests passed (60). No new Opta value found; reports since 2026-12-14 repeat the 38.35% figure or a rounded ~39%. Allow www.football-data.co.uk in the environment network policy.