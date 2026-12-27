# Number checks written down before they were run
One line per check, newest first. These are checks inside a single case, not tests of a pattern. Results go in `docs/why.json`.

## 23 November 2026 case, written 27 December 2026
Already seen when this was written: the day's sector moves, the daily rows of `data/clock.csv` for 11 November to 4 December, press reports, and the seven attack reports.
1. **Profit-taking.** If people were cashing in gains, the sectors that rose most from the close of 30 October to the close of 20 November should have fallen most on 23 November. Eight sectors in `data/clock.csv`. Measure: rank correlation. It holds if it is -0.5 or lower. Eight points is few, so a pass is weak support, not proof.
2. **Ship attacks, count only.** How many reports typed Attack or Hijack fell between the two Mumbai closes, compared with every other Friday-to-Monday gap since 28 February 2026? Unusual means more than nine in ten of the others. No prices are looked at, because the attack log must not be tested against markets before February 2027.
3. **Did it undo itself?** Compare the Nifty's close on 25 November with its close on 20 November.
