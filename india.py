"""India desk: how Indian markets stand now, and how they moved after past oil shocks. Saves docs/india.json.
Only derived figures are saved, never the raw index data. Index levels come from Yahoo Finance's public chart service."""
import json, os, time, urllib.parse, urllib.request
from datetime import datetime, timezone
import numpy as np, pandas as pd
import shock_desk as sd
from update import grab
UA = {"User-Agent": "Mozilla/5.0 (shock-desk research; github.com/hellen0605/shock-desk)"}
SYM = {"Sensex": "^BSESN", "Nifty 50": "^NSEI", "India VIX": "^INDIAVIX", "Banks": "^NSEBANK", "IT": "^CNXIT", "Energy": "^CNXENERGY", "Auto": "^CNXAUTO", "Consumer goods": "^CNXFMCG",
       "Pharma": "^CNXPHARMA", "Metals": "^CNXMETAL", "Real estate": "^CNXREALTY", "World": "^GSPC"}
WAR = "2026-02-27"      # last market day before the war that shut Hormuz
def yahoo(s):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as f: r = json.load(f)["chart"]["result"][0]
    x = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    x = x[~x.index.duplicated(keep="last")]; return x[x.index.dayofweek < 5]
def study(S, sh):
    """Change from the day the oil move began (5 weekdays before the shock date) to 20 weekdays after it, against every other day."""
    rng = np.random.default_rng(5); out = []; H = 20
    for n, x in S.items():
        vix = n == "India VIX"; l = x if vix else np.log(x)
        f = ((l.shift(-H)-l.shift(5))*(1 if vix else 100)).dropna()
        for g, k in (("up", sh[sh.z > 0]), ("down", sh[sh.z < 0])):
            d = [t for t in pd.to_datetime(k.date) if t in f.index]
            if len(d) < 5: continue
            m = float(f[d].mean()); r = np.array([f.values[rng.integers(0, len(f), len(d))].mean() for _ in range(4000)])
            out.append(dict(market=n, oil=g, n=len(d), mean=round(m, 1), median=round(float(f[d].median()), 1), usual=round(float(f.mean()), 1), fell=int((f[d] < 0).sum()),
                            chance=round(float(np.mean(np.abs(r-f.mean()) >= abs(m-f.mean()))), 3)))
    return out
def main():
    S, src = {}, []
    for n, s in SYM.items():
        try: x = grab(lambda: yahoo(s), 2); S[n] = sd.weekdays(x); src.append(dict(name=n, ok=True, through=str(x.index[-1].date())))
        except Exception as e: src.append(dict(name=n, ok=False, error=type(e).__name__))
        time.sleep(1)
    if "Sensex" not in S or "Nifty 50" not in S: raise SystemExit("India index data missing; keeping the last saved copy")
    b, v, fx = sd.load(); S["Rupee per dollar"] = fx; sh, _ = sd.shocks(b, fx); now = []
    for n, x in S.items():
        w = x[:WAR].iloc[-1]; c = lambda k: round(100*float(x.iloc[-1]/x.iloc[-1-k]-1), 1)
        now.append(dict(name=n, last=round(float(x.iloc[-1]), 2), date=str(x.index[-1].date()), week=c(5), month=c(21), year=c(260), war=round(100*float(x.iloc[-1]/w-1), 1), worst=round(100*float(x[WAR:].min()/w-1), 1)))
    base = {n: [[str(k.date()), round(100*float(z/S[n][:WAR].iloc[-1]), 1)] for k, z in S[n]["2026-01-01":].resample("W-FRI").last().dropna().items()] for n in ("Nifty 50", "World")if n in S}
    both = pd.concat([np.log(S["Nifty 50"]).diff(), np.log(b).diff()], axis=1).dropna(); wk = both.resample("W").sum(); wk.columns = ["n", "o"]
    link = dict(last26=round(float(wk.iloc[-26:].corr().iloc[0, 1]), 2), usual=round(float(wk.corr().iloc[0, 1]), 2))
    json.dump(dict(made=datetime.now(timezone.utc).isoformat(timespec="seconds"), now=now, since_war=base, oil_link=link, study=study(S, sh), tests=2*len(S), sources=src), open("docs/india.json", "w"), separators=(",", ":"), allow_nan=False)
    print(len(S), "markets saved", link)
if __name__ == "__main__": main()
