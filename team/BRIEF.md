# How to write the India brief

**Reader:** one person in India who wants to know, in two minutes, what in the world is moving India's economy and shares today.
**Question to answer:** which geopolitical events matter for India now, what the market did, and what foreign and domestic funds did.

## Files
- `docs/brief.json` is what the page shows. Copy it to `docs/briefs/YYYY-MM-DD.json`. If the file for that day exists, do not overwrite it.
- `data/flows.csv` has the columns `date,fii_net_crore,dii_net_crore,source,added_at`. Create it with that header if it is missing. Only add rows, one per trading day, skipping dates already there. Leave a value blank if unknown.
- Run `python check_brief.py` before committing.

## Format of brief.json
`date`, `headline`, `risk` (low, raised or high), `why` and `why_src`, `points` (3 to 6, each with `label`, `text`, `src`), `watch` (2 to 5) and `watch_src`, `made_by`.
A source is `["Name, date", "https link"]`. For our own numbers, link the file at a fixed commit, not at main: `https://github.com/hellen0605/shock-desk/blob/<commit>/docs/india.json`.

## Rules learned from rejected drafts
- **Newest session first.** Check the last trading day against a news report. `india.json` can be a day behind.
- **Do not force the story.** If reports blame US rates, say so, even if this site is about oil.
- **Link is not cause.** "Has tended to fall when oil rose", never "oil is steering".
- **Fund flows both ways.** Give buying days as well as selling days. A figure needs a dated page that shows it. If it cannot be confirmed, leave it out.
- **Avoid pages rewritten daily** as sources. Prefer a dated article.
- **Claims by one side are named as claims.** Look for an independent source such as UKMTO, and for India's own government on harm to Indians.
- **Indians affected** by an attack or crisis abroad come before market colour. Recheck casualty figures just before publishing, and be plain and respectful.
- **Futures and spot prices differ.** Say which one is quoted.
- No advice on trades. No price targets.

## If the market made a big move
Read `docs/pulse.json`. It has the latest prices, the split of each day into world and India, and any alerts. If there is an alert, open a case as `team/WHY.md` describes, and publish it with the brief.

## Before publishing
A separate agent, the Skeptic, checks every claim against its link, using the files and not the writer's explanation. Fix what it finds and ask once more. If it refuses twice, do not publish: keep the last brief, and write what was wrong in `LOG.md`. `made_by` may say it was checked only if it was approved.
