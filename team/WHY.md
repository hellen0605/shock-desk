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

## Verdicts
`solid`: several reports or our own data show it. `likely` (shown as "Best guess"): it fits, but is not shown directly. `part`: true, but not enough by itself.

## Before publishing
Newest case first in the file. Run `python check_why.py`. The Skeptic checks it under the same rule as the brief: refused twice means not published.
