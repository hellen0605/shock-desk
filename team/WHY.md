# The chain of whys
The owner's method: when the Nifty or oil makes a big move, ask why, then ask why again, until the evidence runs out. Cases live in `docs/why.json` and drive the main panel of the dashboard.

## When to open a case
- `docs/pulse.json` lists an alert (a move of twice normal or more), or
- India moves against the rest of the world, or
- a day under `big` in `docs/pulse.json` has no case yet. Work through these, largest first.

## How to build the chain
1. **Ask first whether it is unusual.** Use `size` in `pulse.json`. If the move is ordinary, say so in `gate`. Ordinary days often have no reason worth finding.
2. **Ask why, and answer with evidence.** Three to seven steps, each answering the one before it.
3. **Follow the money at step 2.** Ask who was selling. Take the day's foreign and domestic figures from `data/flows.csv`, and the sectors from `docs/flows.json`. Put them in the step's `money` field (`fii`, `dii`, `to` for the fortnight, `sectors`). Every sale has a buyer, so a net seller is a clue, not a cause. A daily figure has no sector, and a fortnight total has no day: never join the two as if they did. Add large deals that name a fund or company to `docs/deals.json`, with a source. Never name private individuals.
4. **Try to break each answer.** Ask what else should be true if it is right, then look. "US rate fear" should also hit US shares. Write the result even when it fails. A failed check earns the verdict `part`. Set `held` to true, false, or null when it is not settled.
   Look for evidence against your favourite answer, and for rival causes on the same day. Our first draft missed both.
5. **Write any new number check down before running it**, and say so.
6. **Stop honestly.** Stop where the next why cannot be checked. Do not turn a long chain into a bigger claim: each extra step adds doubt.
7. **Say what would prove it wrong** in `wrong`, and how sure we are in `sure`.

## Which data answers which why
| Question | Data | Trap |
|---|---|---|
| Is the move unusual? | `size` in `docs/pulse.json` | An ordinary day may have no reason |
| Was it the world? | `data/clock.csv`: oil, US share futures, US bonds and the rupee over the same hours, one Mumbai close to the next, and Asian markets at their own earlier close | Closing prices from other countries are hours too early or too late |
| Which part of India? | Sector columns in `data/clock.csv` | A sector can fall without moving the Nifty |
| Who sold? | `data/flows.csv` by day, `docs/flows.json` by sector and fortnight | Net totals hide big sellers. A day has no sector and a fortnight has no day |
| What set oil off? | Dated news reports from that day, and `data/attacks.csv`: official UKMTO reports of attacks on ships, with times in UTC | One side's claim is only a claim. An attack report is a clue, not a cause: check that oil moved after it. Some rows are updates of an earlier report, some were reported late, and a quiet log does not mean a quiet Gulf |
| Is the cause real? | The reverse case: did it undo itself when the cause was removed? | World shares usually move too. Do not pick comparison days that suit the story: check them all |

## Verdicts
`solid`: several reports or our own data show it. `likely` (shown as "Best guess"): it fits, but is not shown directly. `part`: true, but not enough by itself.

## Before publishing
Newest case first in the file. Run `python check_why.py`. The Skeptic checks it under the same rule as the brief: refused twice means not published.
