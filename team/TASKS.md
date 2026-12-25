# Tasks
The CEO keeps this list. Top item first. Move finished items to the bottom with the date.

## Next
0. **Researcher, every weekly run.** Open one new case in `docs/why.json`, following `team/WHY.md`. Days in the worst 12 with no case yet: 12 May, 23 November, 9 March, 8 October, 24 September and 11 March 2026. Take 23 November first, because none of our suspects was at the scene. New lead: `data/attacks.csv` holds seven official reports of attacks on ships near the Gulf between the two Mumbai closes. Brent rose 1.8% and US crude 2.7% that day, just under our oil bar. It is a lead only: compare it with other weekends, and look for Indian news too.
0. **Statistician.** The India against AI finding (Nifty and Taiwan) is idea 3 in `IDEAS.csv`. `pulse.py` tests it by itself on sessions after 24 December 2026. Do not call it confirmed before 60 of them. December's one new test is used up three times over, so register no new test before February 2027.
1. **Researcher, milestone 1.** Five shocks still have no source: 1993-09-07, 1996-01-12, 1997-10-03, 1998-06-12, 2000-09-14. Unchecked leads: Oil & Gas Journal archive for 1997 and 1998, and the 1996 and 1998 oil market chronologies. If nothing credible turns up in two runs, leave them as unknown and drop the task.
2. **Data analyst, milestone 3.** `flows.py` now records official daily figures from 24 December 2026 and two years of foreign buying by sector. Next: a free official source for older daily figures. NSE does not answer our job, so leave it alone. When NSDL posts 16 to 31 December, check whether foreigners sold IT and consumer goods, and update the 24 December chain.
3. **Statistician, milestone 4.** Write, before looking at any result, a fair test of "fear fades, a real loss lasts" on a market other than Brent. Enter it in `IDEAS.csv` first. Earliest run: February 2027, because three tests were run in December.
4. **India analyst, milestone 5.** Design the weekly scored call: the question, the odds, the simple guess it must beat, and how it is settled. Then start `data/calls.csv`.
5. **Data analyst, milestone 2.** Compare Indian shares after shocks with world shares after the same shocks, so a global crash is not mistaken for an India effect.

6. **Data analyst.** `attacks.py` now logs official reports of attacks on ships daily. Use it in new chains. Do not test it against oil or the Nifty before February 2027, and enter the rule in `IDEAS.csv` first.
7. **Programmer.** Ideas taken from reading World Monitor's public code (AGPL-3.0: learn from it, never copy code): warn when a feed goes stale, and judge a news count only against its own normal. Its price links leave out India, so do not lean on it for the Nifty.

## Known weak spots
- 2011-05-05 and 2012-07-03 have not been labelled by a second agent.
- Yahoo's Sensex for 24 December 2026 is 82,141; the reported close is 82,179. The Nifty matches.
- Only 6 to 11 oil shocks per sector since 2007. Nothing here is proof.
- Two cause labels are disputed, so they are left out of the pattern count: 2025-04-07 and 2026-07-23.
- The 2011 and 2012 causes explain the last day of each move, not all five days.

## Done
- 25 Dec 2026: seven chains of whys, and the finding that the Nifty has followed oil since the war (`clock.py`, idea 4).
- 25 Dec 2026: 28 of 33 shocks sourced. A second agent agreed with 24 of 26 supply labels.
