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
if __name__ == "__main__":
    from india import yahoo
    S = {}
    for n, s in {"Nifty 50": "^NSEI", "Japan": "^N225", "Korea": "^KS11", "Taiwan": "^TWII", "Hong Kong": "^HSI", "India VIX": "^INDIAVIX", "Banks": "^NSEBANK", "IT": "^CNXIT", "Auto": "^CNXAUTO", "Consumer goods": "^CNXFMCG", "Pharma": "^CNXPHARMA", "Metals": "^CNXMETAL", "Real estate": "^CNXREALTY", "Energy": "^CNXENERGY"}.items():
        S[n] = yahoo(s); time.sleep(.4)
    T, src = table(S)
    for n, x in S.items():
        if n != "Nifty 50": T[n] = 100*(x.reindex(T.index).pct_change(fill_method=None) if n in ("India VIX", "Banks", "IT", "Auto", "Consumer goods", "Pharma", "Metals", "Real estate", "Energy") else x.pct_change(fill_method=None).reindex(T.index))
    T.round(2).to_csv("data/clock.csv"); print(src, T.shape)
