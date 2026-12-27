# Shock Desk

A free, self-updating page that forecasts how much oil will swing over the next five trading days, and keeps score of itself.

## Setup (once)
1. Create a **public** repository and add these files, keeping the folders.
2. Settings > Pages > Source: **GitHub Actions**.
3. Actions > Daily update > **Run workflow**. After that it runs every morning (scheduled for 07:53 India time; GitHub can start late).

## Is it working?
- The page's top bar shows the last update and turns to "Not updating" after 48 hours.
- `docs/status.json` holds the same facts for a program, or Claude, to read.
- The Actions tab shows a green tick or a red cross for each day.

## Files
- `update.py` the daily job. `shock_desk.py` the model and its replay test.
- `data/forecasts.csv` and `data/outcomes.csv` are only ever added to. Git history shows any edit.
- `data/seen.csv` records when each price was first seen, so later tests cannot use revised data.

- `gpr_test.py` tests whether the Geopolitical Risk index helps. Its rules were fixed before the result was seen, and the result is in `docs/gpr_test.json`.
- `gpr_test2.py` tests risk in producer countries over a month, with a stricter bar. The result is in `docs/gpr_test2.json`.

- `map_data.py` builds `docs/map.json` for the interactive map: ship traffic at 28 straits since 2019 and news risk for 44 countries. `docs/map.js` draws it. The libraries in `docs/lib` are open source.

- `india.py` builds `docs/india.json`: how Indian shares, sectors, the rupee and India VIX stand, and how they moved around past oil shocks.
- `team/` holds the AI team's charter, roles, tasks, log and brief rules. `check_brief.py` checks the brief's format.

- `team/CALLS.md` sets the rules of the weekly scored call. `team/CHECKS.md` lists number checks written down before they were run.
- `docs/index.html` is the dashboard and `docs/records.html` the record of tests and past shocks.
- `docs/why.json` holds the chains of whys. `team/WHY.md` explains the method.
- `pulse.py` builds `docs/pulse.json` (prices, the daily split of the Nifty, headlines). The "Live pulse" job runs it about every half hour.

- `clock.py` builds `data/clock.csv` and `docs/drivers.json`: what oil, US futures, bonds, the rupee and Asia did over the same hours as the Nifty.
- `flows.py` builds `docs/flows.json`: daily foreign and domestic fund figures, and foreign buying by sector each fortnight.

- `shock_library.json` holds the sourced cause of each shock. Edit it to add or correct one.
- `get_brent.py` fetches Brent from the US EIA or FRED.

## Correction, 25 December 2026
The Brent series lacks hundreds of days, mostly 1993 to 2006. The first version counted rows as days, which shifted some shocks and their outcomes. Prices now sit on a weekday calendar. Old results are in `data/superseded/`.

## Limits
- It forecasts the size of price swings, not direction. Research only, not investment advice.
- Prices arrive a day or more late, so part of each five-day window may have passed when the forecast is logged (`lag_days`).
- Hormuz ship counts come from radio signals and miss ships that switch them off. They are shown, not yet used by the model.
