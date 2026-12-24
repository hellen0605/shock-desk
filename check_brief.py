"""Checks docs/brief.json before it is published: python check_brief.py. Exits with an error if anything is missing or malformed."""
import json, re, sys
b = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "docs/brief.json", encoding="utf-8")); bad = []
def need(ok, msg):
    if not ok: bad.append(msg)
text = lambda x: isinstance(x, str) and x.strip()
def srcs(x, where):
    need(isinstance(x, list) and x, f"{where}: needs at least one source")
    for s in x or []: need(isinstance(s, list) and len(s) == 2 and text(s[0]) and str(s[1]).startswith("https://"), f"{where}: source must be [name, https link]")
need(re.fullmatch(r"\d{4}-\d\d-\d\d", str(b.get("date"))), "date must be YYYY-MM-DD")
for k in ("headline", "why", "made_by"): need(text(b.get(k)), f"{k} is missing")
need(b.get("risk") in ("low", "raised", "high"), "risk must be low, raised or high")
srcs(b.get("why_src"), "why"); srcs(b.get("watch_src"), "watch")
need(isinstance(b.get("points"), list) and 3 <= len(b["points"]) <= 6, "3 to 6 points")
for p in b.get("points") or []:
    need(text(p.get("label")) and text(p.get("text")), "point needs label and text"); srcs(p.get("src"), p.get("label"))
    need(len(p.get("text", "").split()) <= 70, f"{p.get('label')}: over 70 words")
need(isinstance(b.get("watch"), list) and 2 <= len(b["watch"]) <= 5 and all(text(x) for x in b["watch"]), "2 to 5 things to watch")
words = json.dumps([b.get("headline"), b.get("why"), b.get("watch"), [p.get("text") for p in b.get("points") or []]]).lower()
for w in (r"\b(you|investors) should (buy|sell|hold)", r"price target", r"\bstop.?loss", r"good time to (buy|sell)"): need(not re.search(w, words), f"reads as advice: {w}")
print("OK" if not bad else "\n".join(bad)); sys.exit(bool(bad))
