"""Logs official reports of attacks and scares at sea (UKMTO, the UK navy's shipping desk) to data/attacks.csv.
Source: hormuz.data-tracking.net, a free public copy with no key. Reports: Open Government Licence. Table: CC BY 4.0.
Rows are only ever added. It is a dated clue for "what set oil off?", never proof: a report can follow a price move."""
import csv, datetime as dt, json, os, re, urllib.request

URL, OUT = "https://hormuz.data-tracking.net/api/incidents", "data/attacks.csv"
COLS = ["id", "when_utc", "time_from", "type", "ship", "place", "lat", "lon", "text", "added"]
STATED = re.compile(r"date:?\s*(\d{1,2})\s+([a-z]{3})[a-z]*\.?\s+(\d{4}|\d{2})\b.{0,25}?time:?\s*(\d{2}):?(\d{2})", re.I | re.S)

def rows(j):
    """The table keeps its words in one shared list, and the text columns hold positions in that list."""
    t, words = j["t"], j["s"]
    text = set(t["k"])
    for r in t["r"]:
        yield {c: words[v] if i in text and isinstance(v, int) else v for i, (c, v) in enumerate(zip(t["c"], r))}

def when(r):
    """The report's own stated time wins; the table's time can be hours out."""
    m = STATED.search(r["text"] or "")
    if m:
        try:
            y = int(m[3]) + (2000 if len(m[3]) == 2 else 0)
            return dt.datetime.strptime(f"{m[1]} {m[2]} {y} {m[4]}{m[5]}", "%d %b %Y %H%M"), "report"
        except ValueError:
            pass
    return dt.datetime.fromtimestamp(r["ts"], dt.timezone.utc).replace(tzinfo=None), "table"

def main():
    q = urllib.request.Request(URL, headers={"User-Agent": "shock-desk (github.com/hellen0605/shock-desk)", "Accept": "application/json"})
    with urllib.request.urlopen(q, timeout=30) as g: got = list(rows(json.load(g)))
    if not got: raise SystemExit("no reports in the table: left the log alone")
    old = list(csv.DictReader(open(OUT, encoding="utf-8"))) if os.path.exists(OUT) else []
    seen = {r["id"] for r in old}
    spots = {(r["when_utc"], r["lat"], r["lon"]) for r in old}   # some reports appear twice under two numbers
    new = []
    for r in got:
        w, how = when(r)
        row = dict(id=str(r["id"]), when_utc=w.strftime("%Y-%m-%d %H:%M"), time_from=how, type=str(r["type"]).strip(), ship=str(r["vessel_type"]).strip(), place=str(r["place"]).strip(),
                   lat=str(r["lat"]), lon=str(r["lon"]), text=" ".join(str(r["text"]).split())[:400], added=dt.date.today().isoformat())
        spot = (row["when_utc"], row["lat"], row["lon"])
        if row["id"] in seen or spot in spots: continue
        seen.add(row["id"]); spots.add(spot); new.append(row)
    new.sort(key=lambda r: r["when_utc"])
    with open(OUT, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, COLS)
        if not old: w.writeheader()
        w.writerows(new)
    print(f"{len(got)} reports read, {len(new)} added, {len(old) + len(new)} in the log")

if __name__ == "__main__": main()
