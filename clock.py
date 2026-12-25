"""What the world did between two Mumbai closes. Hourly prices are read at 10:00 UTC (15:30 in Mumbai) each session,
so oil, US share futures, US bonds and the rupee are measured over exactly the same hours as the Nifty."""
import json, time, urllib.parse, urllib.request
import numpy as np, pandas as pd
from india import UA
HOURLY = {"Brent": "BZ=F", "WTI": "CL=F", "US share futures": "ES=F", "US tech futures": "NQ=F", "US bonds": "ZN=F", "Rupee per dollar": "INR=X", "Gold": "GC=F"}
def hourly(s):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?range=729d&interval=1h"
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as f: r = json.load(f)["chart"]["result"][0]
    x = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s")).dropna(); return x[~x.index.duplicated(keep="last")].sort_index()
def at_close(x, D):
    """Last price known at 10:00 UTC on each date in D. A price older than 30 hours is treated as missing, except over a weekend."""
    end = x.index+pd.Timedelta(hours=1); q = pd.Series(x.values, end); out = {}
    for d in D:
        t = d+pd.Timedelta(hours=10, minutes=5); i = q.index.searchsorted(t, side="right")-1
        out[d] = q.iloc[i] if i >= 0 and (t-q.index[i]) <= pd.Timedelta(hours=78 if d.dayofweek == 0 else 30) else np.nan
    return pd.Series(out)
def table(S):
    n = S["Nifty 50"]; D = n.index[n.index >= pd.Timestamp.now().normalize()-pd.Timedelta(days=725)]; T = pd.DataFrame({"Nifty": 100*n.pct_change()}).reindex(D); src = []
    for k, s in HOURLY.items():
        try: x = hourly(s); T[k] = 100*at_close(x, D).pct_change(fill_method=None); src.append(dict(name=k, ok=True, since=str(x.index[0].date())))
        except Exception as e: src.append(dict(name=k, ok=False, error=type(e).__name__))
        time.sleep(.5)
    return T, src
WAR = "2026-02-28"      # the war began on Saturday 28 February 2026
SUSPECT = {"Oil": ("Oil", 1), "US shares": ("US share futures", -1), "Asian shares": ("Asia", -1), "US rates": ("US bonds", -1), "Rupee": ("Rupee per dollar", 1)}      # +1: harmful when it rises. US bonds fall when US rates rise.
def prepare(T):
    """Oil is the smaller of the Brent and WTI moves, and zero when they disagree, so a change of contract in one cannot fake a jump."""
    b, w = T["Brent"], T["WTI"]; T["Oil"] = np.where(b.isna() | w.isna(), np.nan, np.where(np.sign(b) == np.sign(w), np.sign(b)*np.minimum(b.abs(), w.abs()), 0.0))
    T["Asia"] = T[["Japan", "Korea", "Taiwan", "Hong Kong"]].mean(axis=1); return T
def drivers(T):
    """A description of what happened, not a pre-registered test. 'At the scene' was fixed before the worst days were looked at: at least one normal day's move (one standard deviation over the whole table) in the harmful direction."""
    sd = {k: float(T[c].std()) for k, (c, _) in SUSPECT.items()}; war = T[WAR:]; pre = T[:"2026-02-27"]; o = sd["Oil"]
    def group(z):
        z = z.dropna(subset=["Oil", "Nifty"]); g = {}
        for k, m in (("jump", z["Oil"] >= o), ("quiet", z["Oil"].abs() < o), ("drop", z["Oil"] <= -o)): y = z.Nifty[m]; g[k] = dict(n=int(m.sum()), fell=int((y < 0).sum()), mean=round(float(y.mean()), 2) if len(y) else None)
        q = z[(z["Oil"] >= o) & (z["US share futures"] > -sd["US shares"])]; g["jump_us_calm"] = dict(n=len(q), fell=int((q.Nifty < 0).sum()))
        g["link"] = round(float(z["Oil"].corr(z.Nifty)), 2); g["sessions"] = len(z); g["dots"] = [[round(float(a), 1), round(float(b), 2)] for a, b in zip(z["Oil"], z.Nifty)]; return g
    yr = T.iloc[-250:]; worst = yr.Nifty.nsmallest(12); rest = war.index.difference(worst.index)
    at = lambda d, k: (lambda v: None if np.isnan(v) else bool(v*SUSPECT[k][1] >= sd[k]))(float(T.at[d, SUSPECT[k][0]]))
    rows = [dict(date=str(d.date()), move=round(float(v), 2), s={k: dict(v=None if np.isnan(T.at[d, c]) else round(float(T.at[d, c]), 1), at=at(d, k)) for k, (c, _) in SUSPECT.items()}) for d, v in worst.items()]
    base = {k: [sum(1 for d in rest if at(d, k)), sum(1 for d in rest if at(d, k) is not None)] for k in SUSPECT}
    X = {"Asian shares": T["Asia"].fillna(0), "US shares": T["US share futures"], "Oil": T["Oil"], "US rates": T["US bonds"]}; Z = pd.DataFrame(X).join(T.Nifty).dropna(); days = []
    for i in range(max(120, len(Z)-60), len(Z)):      # weights come only from the 120 sessions before the day
        h = Z.iloc[i-120:i]; A = np.c_[np.ones(len(h)), h[list(X)]]; b, *_ = np.linalg.lstsq(A, h.Nifty, rcond=None); e = h.Nifty-A@b; z = Z.iloc[i]
        part = {k: round(float(b[j+1]*z[k]), 2) for j, k in enumerate(X)}; days.append(dict(date=str(Z.index[i].date()), move=round(float(z.Nifty), 2), parts=part, own=round(float(z.Nifty)-sum(part.values()), 2), size=round(abs(float(z.Nifty))/float(h.Nifty.std()), 1), fits=round(100*float(1-e.var()/h.Nifty.var()))))
    since = war.drop(worst.index, errors="ignore").dropna(subset=["Oil", "Nifty"])
    return dict(made=str(pd.Timestamp.now("UTC"))[:16], through=str(T.index[-1].date()), normal={k: round(v, 2) for k, v in sd.items()}, before=group(pre), since=group(war), since_without_worst=round(float(since["Oil"].corr(since.Nifty)), 2), before_last60=round(float(pre.iloc[-60:]["Oil"].corr(pre.iloc[-60:].Nifty)), 2), recent=dict(link=round(float(war.iloc[-40:]["Oil"].corr(war.iloc[-40:].Nifty)), 2), n=40), worst=rows, base=base, days=days)
if __name__ == "__main__":
    from india import yahoo
    S = {}
    for n, s in {"Nifty 50": "^NSEI", "Japan": "^N225", "Korea": "^KS11", "Taiwan": "^TWII", "Hong Kong": "^HSI", "India VIX": "^INDIAVIX", "Banks": "^NSEBANK", "IT": "^CNXIT", "Auto": "^CNXAUTO", "Consumer goods": "^CNXFMCG", "Pharma": "^CNXPHARMA", "Metals": "^CNXMETAL", "Real estate": "^CNXREALTY", "Energy": "^CNXENERGY"}.items():
        S[n] = yahoo(s); time.sleep(.4)
    T, src = table(S)
    for n, x in S.items():
        if n != "Nifty 50": T[n] = 100*(x.reindex(T.index).pct_change(fill_method=None) if n in ("India VIX", "Banks", "IT", "Auto", "Consumer goods", "Pharma", "Metals", "Real estate", "Energy") else x.reindex(x.index.union(T.index)).ffill().reindex(T.index).where(T.index <= x.index[-1]).pct_change(fill_method=None))      # Asian markets at their own earlier close, over the same dates as the Nifty
    T.round(4).to_csv("data/clock.csv"); json.dump(dict(drivers(prepare(T)), sources=src), open("docs/drivers.json", "w"), separators=(",", ":"), allow_nan=False); print(src, T.shape)
