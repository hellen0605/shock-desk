# The weekly call
Written 27 December 2026. No call has been made yet. This is the live record of milestone 5. The first call is due at the weekly run of 3 January 2027, unless the owner objects. **This describes risk. It is not advice.**

## The question
Will the Nifty 50 close at least 1% below its previous close on one or more of the next five regular sessions?

- "Regular sessions" are the exchange's normal weekday sessions. Holidays, weekend sessions and the Diwali evening session do not count. A day that ends early still counts if the exchange publishes a close.
- The "previous close" is always that of the previous regular session, also when working out the guesses.
- One call at a time. The next is due at the first weekly run after the last one is settled, so no two overlap.

## The odds
Between 5% and 95%, with one or two sentences of reasons and links. We are looking for world events: oil, shipping, war, sanctions, US rates. Indian causes are allowed, and so is "no good reason, so we stay at the simple guess".

## The three guesses to beat
Code works them out from closes up to the day before the call, and they are written in the same row.
1. **Usual rate:** how often it happened in the last 250 completed five-session stretches. On 24 December 2026 that was 42%.
2. **Coin toss:** always 50%. In a small look back, the Skeptic found that this beat the usual rate, so beating the usual rate alone would prove little.
3. **Recent mood:** halfway between the usual rate and the rate in the last 20 completed stretches. This follows calm and rough spells without any news.

Only beating the third would suggest that following world events helped.

## No skipping, no late calls
- A call counts only if the GitHub job that its push starts was created before 09:00 India time on the first session. The row links to that job once it exists, in the results file.
- If a call is due and none is made in time, the next weekly run writes a row marked `missed`, and it is scored with an error of 0.25 or that of the worst of the three guesses, whichever is larger.
- For each call the first valid row counts. A correction is a new row with a note.

## How it is settled
- Yes, if on any of the five sessions the close divided by the previous close is 0.99 or less, without rounding.
- Closes come from Yahoo. If the worst day is between -0.95% and -1.05%, or a close is missing, the exchange's own published close decides.
- The six closes used and their source are stored in the results row, because `data/clock.csv` is rewritten every day.

## The score
Error = (odds minus what happened) squared, with 1 for yes and 0 for no. Lower is better. The guesses are scored in the same way.
- Before 100 results, the page gives only the average errors and says it is too early to claim skill.
- There is one test, on exactly the first 100 due calls, missed ones included. The code is written and committed before call 1 is made. It takes the difference in error for each call (team minus guess), redraws blocks of four calls in a row 10,000 times with seed 0, and reads the range from the 2.5th to the 97.5th percentile of the average. The team shows skill only if the range is wholly in its favour against all three guesses.
- If it fails, the page says so. The same record is not tested again.

## The honest limit
100 calls will take at least two years, and longer with holidays. Asking more questions each week would look faster, but the answers would mostly move together.

## Showing it
The page always shows the odds beside the three guesses, with the line "This describes risk. It is not advice."

## The files
- `data/calls.csv`: `id,made_at,first_session,status,odds,usual_rate,coin,recent_mood,reason,sources,note`
- `data/call_results.csv`: `id,settled_at,closes,closes_source,worst_day,happened,err_team,err_usual,err_coin,err_mood,job_link,note`

Both are only ever added to, under the same rule as the other logs in the charter.
