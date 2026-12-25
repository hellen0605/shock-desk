"""Checks docs/why.json before it is published: python check_why.py"""
import json, re, sys
d = json.load(open("docs/why.json", encoding="utf-8")); bad = []; ids = set()
def need(ok, m):
    if not ok: bad.append(m)
for c in d["cases"]:
    w = c.get("id", "?"); need(w not in ids, f"{w}: id used twice"); ids.add(w); need(re.fullmatch(r"\d{4}-\d\d-\d\d", c.get("date", "")), f"{w}: date")
    for k in ("title", "short", "gate", "root", "wrong", "sure"): need(isinstance(c.get(k), str) and c[k].strip(), f"{w}: {k} is missing")
    need(3 <= len(c.get("steps", [])) <= 7, f"{w}: 3 to 7 whys")
    for i, s in enumerate(c.get("steps", []), 1):
        for k in ("q", "a", "place"): need(s.get(k), f"{w} step {i}: {k} is missing")
        need(len(s.get("a", "").split()) <= 60, f"{w} step {i}: answer over 60 words"); need(s.get("verdict") in ("solid", "likely", "part", "no"), f"{w} step {i}: verdict")
        need(isinstance(s.get("loc"), list) and len(s["loc"]) == 2 and abs(s["loc"][0]) <= 180 and abs(s["loc"][1]) <= 90, f"{w} step {i}: loc is [longitude, latitude]")
        need(s.get("src") and all(x[1].startswith("https://") for x in s["src"]), f"{w} step {i}: needs an https source")
        if s.get("test"): need("held" in s and s["held"] in (True, False, None) and s.get("result"), f"{w} step {i}: a test needs held and result")
    need(any(s.get("test") for s in c.get("steps", [])), f"{w}: at least one why must be tested")
print("OK" if not bad else "\n".join(bad)); sys.exit(bool(bad))
