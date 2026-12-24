"""Shock Desk v0: free oil -> rupee risk model.
Run: pip install numpy pandas ; python shock_desk.py
Forecasts next-5-trading-day volatility and lists past Brent shocks. Research tool, not trading advice."""
import os, sys
import numpy as np, pandas as pd
D = os.environ.get("SHOCK_DATA", "data")
B = "https://raw.githubusercontent.com/datasets/"
URL = {"brent": B+"oil-prices/main/data/brent-daily.csv",
       "vix": B+"finance-vix/main/data/vix-daily.csv",
       "fx": B+"exchange-rates/main/data/daily.csv"}
def get(n):
    p = os.path.join(D, n+".csv")
    return pd.read_csv(p if os.path.exists(p) else URL[n])
def weekdays(s):
    """The Brent series lacks hundreds of days, mostly 1993 to 2006. Put prices on a Monday-to-Friday calendar and carry
    the last one forward, so 'five days' and '120 days' mean the same everywhere. A gap's move lands on the day it ends."""
    return s.asfreq("B").ffill() if len(s) else s
def raw_brent():
    b = get("brent"); return pd.Series(b.Price.values, pd.to_datetime(b.Date)).dropna().sort_index()
def load():
    b = raw_brent(); b = b[b.index.dayofweek < 5]
    v = get("vix"); v = pd.Series(v.CLOSE.values, pd.to_datetime(v.DATE))
    f = get("fx"); f = f[f.Country == "India"]
    f = pd.Series(f["Exchange rate"].values, pd.to_datetime(f.Date))
    v, f = v.dropna().sort_index(), f.dropna().sort_index()
    return [weekdays(b), v, weekdays(f)]
def rv(r, n): return np.sqrt((r**2).rolling(n).mean()*252)*100   # annualised %
def table(price, extra, start):
    r = np.log(price).diff()
    fl = 1.0                                                     # floor avoids log(0)
    X = pd.DataFrame({f"rv{n}": np.log(rv(r, n).clip(lower=fl)) for n in (5, 22, 66)})
    for k, s in extra.items(): X[k] = s.reindex(X.index, method="ffill", limit=5)
    y = np.log(rv(r, 5).shift(-5).clip(lower=fl)).rename("y")
    return X[X.index >= start], y[y.index >= start]
def fit(X, y):
    m, s = X.mean(), X.std()
    A = np.c_[np.ones(len(X)), (X-m)/s]
    return m, s, np.linalg.lstsq(A, y, rcond=None)[0]
def pred(M, X): m, s, c = M; return np.c_[np.ones(len(X)), (X-m)/s] @ c
def walk(X, y, sets, first):
    d = X.join(y).dropna(); out = []
    d["pos"] = np.arange(len(d))
    for yr in range(first, d.index[-1].year+1):
        te = d[d.index.year == yr]
        if te.empty: continue
        tr = d[d.pos < te.pos.iloc[0]-5]                          # gap: no target overlaps the test year
        te = te[te.pos % 5 == 0]                                  # non-overlapping weeks
        o = pd.DataFrame({"y": te.y, "no_change": te.rv22}, te.index)
        for k, c in sets.items(): o[k] = pred(fit(tr[c], tr.y), te[c])
        out.append(o)
    return pd.concat(out)
def boot(a, b, n=4000, L=13):
    """95% CI for % error cut of b versus a, block bootstrap over quarters"""
    g = np.random.default_rng(0); T = len(a); a, b = np.asarray(a), np.asarray(b); r = []
    for _ in range(n):
        i = (g.integers(0, T-L, T//L+1)[:, None]+np.arange(L)).ravel()[:T]
        r.append(100*(1-b[i].mean()/a[i].mean()))
    return np.percentile(r, [2.5, 97.5])
def shocks(b, fx, z=3, gap=60, H=120):
    real = raw_brent().index; stale = pd.Series(b.index, b.index).where(b.index.isin(real)).ffill()
    age = pd.Series([np.busday_count(x.date(), t.date()) for t, x in stale.items()], b.index)   # weekdays since a real price
    lb = np.log(b); r5 = lb.diff(5); sd = lb.diff().rolling(250).std().shift(5)*np.sqrt(5)
    Z = (r5/sd).dropna(); last = -10**9; rows = []; lf = np.log(fx)
    for t in Z.index[Z.abs() > z]:
        i = b.index.get_loc(t)
        if i-last < gap or age.iloc[i] > 0 or age.iloc[i-5] > 3: continue   # needs a real price today and a fresh one before
        last = i
        if i+H >= len(b): keep = np.nan
        else: keep = (lb.iloc[i+H]-lb.iloc[i-5])/r5[t]
        def f(h):
            j = lf.index.searchsorted(t, side="right")-1
            return 100*(lf.iloc[j+h]-lf.iloc[j]) if j >= 0 and j+h < len(lf) else np.nan
        rows.append(dict(date=t.date(), brent=b[t], move_5d_pct=100*(np.exp(r5[t])-1), z=Z[t], kept_after_120d=keep,
             path="open" if np.isnan(keep) else ("lasted" if keep >= .5 else "faded"), usdinr_60d_pct=f(60)))
    return pd.DataFrame(rows), Z
def main():
    b, v, fx = load(); lv = np.log(v)
    print("data to:", b.index[-1].date(), v.index[-1].date(), fx.index[-1].date())
    H = ["rv5", "rv22", "rv66"]
    XB, yB = table(b, {"vix": lv}, "1990-01-01")
    bv = np.log(rv(np.log(b).diff(), 22))
    XR, yR = table(fx, {"vix": lv, "oilvol": bv}, "1994-01-01")
    res = []; now = []
    for nm, X, y, S in (("Brent", XB, yB, {"history": H, "history+vix": H+["vix"]}),
                        ("USDINR", XR, yR, {"history": H, "history+vix": H+["vix"], "history+vix+oil": H+["vix", "oilvol"]})):
        o = walk(X, y, S, 2005); e = o.drop(columns="y").sub(o.y, axis=0)**2
        for k in e:
            ref = "no_change" if k == "history" else "history"
            ci = boot(e[ref], e[k]) if k != "no_change" else (np.nan, np.nan)
            res.append(dict(market=nm, model=k, weeks=len(o), mse=e[k].mean(), versus=ref,
                            error_cut_pct=100*(1-e[k].mean()/e[ref].mean()), lo=ci[0], hi=ci[1]))
        k = list(S)[1]; d = X.join(y).dropna(); x = X[S[k]].dropna().iloc[[-1]]
        q = (o.y-o[k]).quantile([.1, .9]).values; p = pred(fit(d[S[k]], d.y), x)[0]
        now.append(dict(market=nm, as_of=x.index[0].date(), vol_last22d=np.exp(x.rv22.iloc[0]), forecast_5d=np.exp(p),
                        lo80=np.exp(p+q[0]), hi80=np.exp(p+q[1]), hist_median=np.exp(d.y.median())))
    res, now = pd.DataFrame(res), pd.DataFrame(now)
    s, Z = shocks(b, fx)
    s.round(3).to_csv("shocks.csv", index=False); res.round(4).to_csv("scoreboard.csv", index=False)
    now.round(3).to_csv("forecast_now.csv", index=False)
    pd.set_option("display.width", 200)
    print(res.round(3).to_string()); print(now.round(2).to_string()); print(s.round(2).to_string())
    print("latest z", round(Z.iloc[-1], 2), "| max |z| last 60d", round(Z.iloc[-60:].abs().max(), 2))
    c = s[s.path != "open"]; up = c[c.z > 0]; dn = c[c.z < 0]
    for n, g in (("up", up), ("down", dn)): print(n, len(g), g.path.value_counts().to_dict(), "median kept", round(g.kept_after_120d.median(), 2))
    # control: same 60-day USDINR change on every non-shock day since 1994
    lf = np.log(fx[fx.index >= "1994"]); base = 100*(lf.shift(-60)-lf).dropna()
    for n, g in (("up", up), ("down", dn)):
        w = g[pd.to_datetime(g.date) >= "1994"].usdinr_60d_pct.dropna()
        g0 = np.random.default_rng(1); m = [g0.choice(base, len(w)).mean() for _ in range(10000)]
        print("USDINR 60d after", n, "shock: mean %.2f n=%d | all days %.2f | two-sided p=%.3f" % (w.mean(), len(w), base.mean(), np.mean(np.abs(np.array(m)-base.mean()) >= abs(w.mean()-base.mean()))))
if __name__ == "__main__": main()
