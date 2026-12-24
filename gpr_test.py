"""Does the Geopolitical Risk (GPR) index improve the oil forecast beyond past swings and VIX?

RULES, fixed before the result was seen (see the Git history of this file):
- Question: Brent, size of swings over the next 5 trading days. Same replay as the site: weekly, 2005 onward,
  each year forecast by a model fitted only on earlier data.
- Baseline: past swings (5, 22, 66 days) + VIX.   Test model: baseline + GPR 7-day and 30-day averages (logs).
- Delay: GPR is published on Mondays, so only values at least 8 days old are used.
- PASS only if the whole 95% range of the error cut is above zero. Anything else is NO CLEAR GAIN, or WORSE.
- Everything under "extra" is exploratory and cannot change the verdict.
Runs once, then keeps its result. Editing this file changes its fingerprint and triggers a new run.

GPR data: Caldara and Iacoviello (2022), Measuring Geopolitical Risk, American Economic Review 112(4). CC BY.
"""
import hashlib, io, json, os, re, sys, urllib.parse, urllib.request
from datetime import datetime, timezone
import numpy as np, pandas as pd
import shock_desk as sd

PAGE, OUT, LAG = "https://www.matteoiacoviello.com/gpr.htm", "docs/gpr_test.json", 8
H = ["rv5", "rv22", "rv66"]; BASE = H+["vix"]

def fetch(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "shock-desk research (github.com/hellen0605/shock-desk)"}), timeout=90).read()
def load_gpr():
    html = fetch(PAGE).decode("latin-1")
    links = [l for l in re.findall(r"""(?:href|HREF)\s*=\s*["']?([^"'\s>]+)""", html) if "daily" in l.lower() and re.search(r"\.xlsx?$", l, re.I)]
    if not links: raise RuntimeError("no daily GPR file linked on the page")
    links.sort(key=lambda l: ("recent" not in l.lower(), -int((re.findall(r"(\d{8})", l) or ["0"])[0])))
    url = urllib.parse.urljoin(PAGE, links[0]); d = pd.read_excel(io.BytesIO(fetch(url)))
    d.columns = [str(c).strip().upper() for c in d.columns]
    day = pd.to_datetime(pd.to_numeric(d["DAY"], errors="coerce").dropna().astype(int).astype(str), format="%Y%m%d")
    g = d.loc[day.index, ["GPRD", "GPRD_ACT", "GPRD_THREAT"]].apply(pd.to_numeric, errors="coerce").set_index(pd.DatetimeIndex(day.values)).sort_index()
    return g[~g.index.duplicated()].dropna(), url

def feats(s, idx, name, lag):
    """Averages as they could have been known on each day: calendar-day series, delayed by lag days."""
    s = s.asfreq("D").interpolate(limit=3); out = {}
    for n in (7, 30):
        m = np.log(s.rolling(n).mean().clip(lower=1)); m.index = m.index+pd.Timedelta(days=lag)
        out[f"{name}{n}"] = m.reindex(idx, method="ffill", limit=10)
    return pd.DataFrame(out)

def compare(X, y, base, plus, where=None):
    keep = X[list(dict.fromkeys(base+plus))].dropna().index
    o = sd.walk(X.loc[keep], y, {"a": base, "b": plus}, 2005)
    if where is not None: o = o[where.reindex(o.index).fillna(False).astype(bool)]
    ea, eb = (o.a-o.y)**2, (o.b-o.y)**2; lo, hi = sd.boot(ea, eb)
    return dict(weeks=len(o), cut=round(100*(1-eb.mean()/ea.mean()), 2), lo=round(float(lo), 2), hi=round(float(hi), 2)), o

def run(g, b, v, fx):
    X, y = sd.table(b, {"vix": np.log(v)}, "1990-01-01")
    for n, c, lag in (("all", "GPRD", LAG), ("act", "GPRD_ACT", LAG), ("thr", "GPRD_THREAT", LAG), ("now", "GPRD", 0)):
        X = X.join(feats(g[c], X.index, n, lag))
    F = lambda n: [n+"7", n+"30"]
    main, o = compare(X, y, BASE, BASE+F("all"))
    verdict = "pass" if main["lo"] > 0 else "worse" if main["hi"] < 0 else "none"
    high = X["all30"] > X["all30"].expanding(500).quantile(.9)        # top tenth of risk so far, no peeking ahead
    XR, yR = sd.table(fx, {"vix": np.log(v)}, "1994-01-01"); XR = XR.join(feats(g.GPRD, XR.index, "all", LAG))
    extra = [("Instead of VIX, not on top of it", compare(X, y, H, H+F("all"))[0]),
             ("Threats only", compare(X, y, BASE, BASE+F("thr"))[0]), ("Acts only", compare(X, y, BASE, BASE+F("act"))[0]),
             ("Only weeks when risk was high", compare(X, y, BASE, BASE+F("all"), high)[0]),
             ("If the index came out instantly", compare(X, y, BASE, BASE+F("now"))[0]),
             ("Rupee instead of oil", compare(XR, yR, BASE, BASE+F("all"))[0])]
    # control: the same index slid to the wrong years. A real signal should beat nearly all of these
    rng = np.random.default_rng(7); fake = []; N = len(g)
    for _ in range(100):
        s = pd.Series(np.roll(g.GPRD.values, int(rng.integers(730, N-730))), g.index)
        Z = X[BASE].join(feats(s, X.index, "all", LAG)); w = sd.walk(Z.dropna(), y, {"a": BASE, "b": BASE+F("all")}, 2005)
        fake.append(100*(1-((w.b-w.y)**2).mean()/((w.a-w.y)**2).mean()))
    return dict(status="done", verdict=verdict, main=main, extra=[dict(name=n, **r) for n, r in extra],
                control=dict(runs=100, median=round(float(np.median(fake)), 2), best=round(max(fake), 2), beat_real=int(sum(f >= main["cut"] for f in fake))))

def main():
    me = hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:12]
    if os.path.exists(OUT):
        old = json.load(open(OUT))
        if old.get("status") == "done" and old.get("test") == me: print("already done", old["verdict"]); return
    stamp = dict(test=me, ran_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    try:
        g, url = load_gpr(); g.to_csv("data/gpr.csv", index_label="date"); b, v, fx = sd.load()
        r = dict(run(g, b, v, fx), **stamp, file=url, gpr_from=str(g.index[0].date()), gpr_to=str(g.index[-1].date()), delay_days=LAG)
    except Exception as e:
        r = dict(status="error", error=f"{type(e).__name__}: {str(e)[:200]}", **stamp)
    json.dump(r, open(OUT, "w"), indent=1); print(json.dumps(r, indent=1))
    if r["status"] != "done": sys.exit(1)

if __name__ == "__main__": main()
