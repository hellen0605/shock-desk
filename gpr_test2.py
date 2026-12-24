"""Second test: does risk in oil-PRODUCING COUNTRIES improve the forecast of oil swings over the next MONTH?

RULES, fixed before the result was seen (see the Git history of this file):
- Question: Brent, size of swings over the next 21 trading days. Non-overlapping months, 2005 onward,
  each year forecast by a model fitted only on earlier data (21-day gap).
- Baseline: past swings (5, 22, 66 days) + VIX.
- Test model: baseline + producer risk (last published month, and its 12-month average).
  Producer risk = average log share of articles for Saudi Arabia, Russia and Venezuela, counted equally.
  Iran, Iraq, Kuwait, the UAE, Nigeria and Libya are NOT in this index, so they cannot be tested here.
- Delay: a month's value is used only from the 8th of the following month (it is published at the start of it).
- Stricter than test 1, because this is the second idea tried. PASS needs BOTH:
  (a) the whole 97.5% range of the error cut above zero, and
  (b) at most 5 of 200 scrambled-year copies doing as well.
- Everything under "extra" is exploratory and cannot change the verdict.
GPR data: Caldara and Iacoviello (2022), American Economic Review 112(4). CC BY.
"""
import hashlib, io, json, os, re, sys, urllib.parse
from datetime import datetime, timezone
import numpy as np, pandas as pd
import shock_desk as sd
from gpr_test import fetch, PAGE

OUT, HZ, DAY = "docs/gpr_test2.json", 21, 8
MAIN = ["SAU", "RUS", "VEN"]; BASE = ["rv5", "rv22", "rv66", "vix"]

def load():
    html = fetch(PAGE).decode("latin-1")
    links = [l for l in re.findall(r"""(?:href|HREF)\s*=\s*["']?([^"'\s>]+)""", html) if "gpr_export" in l.lower() and re.search(r"\.xlsx?$", l, re.I)]
    links.sort(key=lambda l: -int((re.findall(r"(\d{6,8})", l) or ["999999"])[0]))
    url = urllib.parse.urljoin(PAGE, links[0] if links else "gpr_files/data_gpr_export.xls")
    d = pd.read_excel(io.BytesIO(fetch(url))); d.columns = [str(c).strip().upper() for c in d.columns]
    d["M"] = pd.to_datetime(d["MONTH"], errors="coerce"); d = d.dropna(subset=["M"]).set_index("M").sort_index()["1985":]
    g = d[["GPR"]+[c for c in d if re.fullmatch(r"GPRC_[A-Z]{3}", c)]].apply(pd.to_numeric, errors="coerce")
    return g.dropna(subset=["GPR"]), url

def risk(g, names):
    c = ["GPR" if n == "GPR" else "GPRC_"+n for n in names]
    return np.log(g[c].clip(lower=0)+.01).mean(axis=1)
def feats(s, idx, name):
    f = pd.DataFrame({name+"1": s, name+"12": s.rolling(12).mean()})
    f.index = f.index+pd.DateOffset(months=1)+pd.Timedelta(days=DAY-1)      # known from the 8th of the next month
    return f.reindex(idx, method="ffill", limit=60)

def target(price):
    X, _ = sd.table(price, {}, "1987-01-01"); r = np.log(price).diff()
    return X, np.log(sd.rv(r, HZ).shift(-HZ).clip(lower=1)).rename("y")
def walk(X, y, sets):
    d = X.join(y).dropna(); d["pos"] = np.arange(len(d)); out = []
    for yr in range(2005, d.index[-1].year+1):
        te = d[d.index.year == yr]
        if te.empty: continue
        tr = d[d.pos < te.pos.iloc[0]-HZ]; te = te[te.pos % HZ == 0]
        o = pd.DataFrame({"y": te.y, "rv22": te.rv22}, te.index)
        for k, c in sets.items(): o[k] = sd.pred(sd.fit(tr[c], tr.y), te[c])
        out.append(o)
    return pd.concat(out)
def boot(a, b, q, n=8000, L=6):
    g = np.random.default_rng(0); T = len(a); a, b = np.asarray(a), np.asarray(b); r = []
    for _ in range(n):
        i = (g.integers(0, T-L, T//L+1)[:, None]+np.arange(L)).ravel()[:T]; r.append(100*(1-b[i].mean()/a[i].mean()))
    return np.percentile(r, [(100-q)/2, 50+q/2])
def compare(X, y, plus, q=95):
    o = walk(X[BASE+plus], y, {"a": BASE, "b": BASE+plus}); ea, eb = (o.a-o.y)**2, (o.b-o.y)**2; lo, hi = boot(ea, eb, q)
    return dict(weeks=len(o), cut=round(100*(1-eb.mean()/ea.mean()), 2), lo=round(float(lo), 2), hi=round(float(hi), 2)), o

def run(g, b, v, fx, shuffles=200):
    X, y = target(b); X["vix"] = np.log(v).reindex(X.index, method="ffill", limit=5); X = X["1990":]
    P = lambda names, n: feats(risk(g, names), X.index, n)
    main, o = compare(X.join(P(MAIN, "p")), y, ["p1", "p12"], 97.5)
    extra = [(n, compare(X.join(P(c, "e")), y, ["e1", "e12"])[0]) for n, c in (("Saudi Arabia only", ["SAU"]), ("Russia only", ["RUS"]),
             ("Venezuela only", ["VEN"]), ("Israel, a rough stand-in for Iran tensions", ["ISR"]), ("World index, next month", ["GPR"]))]
    XR, yR = target(fx); XR["vix"] = np.log(v).reindex(XR.index, method="ffill", limit=5); XR = XR["1994":]
    extra.append(("Rupee instead of oil", compare(XR.join(feats(risk(g, MAIN), XR.index, "p")), yR, ["p1", "p12"])[0]))
    s = risk(g, MAIN).dropna(); rng = np.random.default_rng(11); fake = []
    for _ in range(shuffles):
        z = pd.Series(np.roll(s.values, int(rng.integers(24, len(s)-24))), s.index)
        w = walk(X.join(feats(z, X.index, "p")), y, {"a": BASE, "b": BASE+["p1", "p12"]})
        fake.append(100*(1-((w.b-w.y)**2).mean()/((w.a-w.y)**2).mean()))
    beat = int(sum(f >= main["cut"] for f in fake))
    base = dict(vs_last_month=round(100*(1-((o.a-o.y)**2).mean()/((o.rv22-o.y)**2).mean()), 1))
    verdict = "pass" if main["lo"] > 0 and beat <= shuffles*.025 else "worse" if main["hi"] < 0 else "none"
    return dict(status="done", verdict=verdict, main=main, base=base, extra=[dict(name=n, **r) for n, r in extra],
                control=dict(runs=shuffles, median=round(float(np.median(fake)), 2), best=round(float(max(fake)), 2), beat_real=beat))

def main():
    me = hashlib.sha256(open(__file__, "rb").read()).hexdigest()[:12]
    if os.path.exists(OUT):
        old = json.load(open(OUT))
        if old.get("status") == "done" and old.get("test") == me: print("already done", old["verdict"]); return
    stamp = dict(test=me, ran_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
    try:
        g, url = load(); g.to_csv("data/gpr_countries.csv", index_label="month"); b, v, fx = sd.load()
        r = dict(run(g, b, v, fx), **stamp, file=url, gpr_from=str(g.index[0].date()), gpr_to=str(g.index[-1].date()))
    except Exception as e:
        r = dict(status="error", error=f"{type(e).__name__}: {str(e)[:200]}", **stamp)
    json.dump(r, open(OUT, "w"), indent=1); print(json.dumps(r, indent=1))
    if r["status"] != "done": sys.exit(1)

if __name__ == "__main__": main()
