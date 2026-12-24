"""First look: which free India sources answer from here, and how did Indian markets move after world shocks?
Saves only derived figures to docs/india_check.json, never the raw market data."""
import json, os, re, time, urllib.parse, urllib.request
from datetime import datetime, timezone
import numpy as np, pandas as pd
import shock_desk as sd
UA = {"User-Agent": "Mozilla/5.0 (shock-desk research; github.com/hellen0605/shock-desk)"}
def get(u, t=40): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=t)
SYM = {"Sensex": "^BSESN", "Nifty 50": "^NSEI", "India VIX": "^INDIAVIX", "Banks": "^NSEBANK", "IT": "^CNXIT", "Energy": "^CNXENERGY", "Auto": "^CNXAUTO", "Consumer goods": "^CNXFMCG",
       "Pharma": "^CNXPHARMA", "Metals": "^CNXMETAL", "Real estate": "^CNXREALTY", "World shares (S&P 500)": "^GSPC"}
def yahoo(s):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d"
    r = json.load(get(u))["chart"]["result"][0]
    x = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return x[~x.index.duplicated(keep="last")]
def main():
    out = dict(made=datetime.now(timezone.utc).isoformat(timespec="seconds"), sources=[]); S = {}
    for n, s in SYM.items():
        try: x = yahoo(s); S[n] = sd.weekdays(x[x.index.dayofweek < 5]); out["sources"].append(dict(name=n, ok=True, rows=len(x), start=str(x.index[0].date()), end=str(x.index[-1].date()), last=round(float(x.iloc[-1]), 2)))
        except Exception as e: out["sources"].append(dict(name=n, ok=False, error=f"{type(e).__name__}: {str(e)[:90]}"))
        time.sleep(1.5)
    for n, u in (("NSDL foreign investor flows", "https://www.fpi.nsdl.co.in/web/Reports/Yearwise.aspx?RptType=6"), ("NSDL latest flows", "https://www.fpi.nsdl.co.in/web/Reports/Latest.aspx"),
                 ("GDELT news about India", "https://api.gdeltproject.org/api/v2/doc/doc?query=india%20oil%20sourcecountry:india&mode=timelinevol&timespan=3m&format=json"),
                 ("RBI press releases", "https://www.rbi.org.in/pressreleases_rss.xml"), ("PIB India releases", "https://www.pib.gov.in/RssMain.aspx?ModId=6&Lang=1&Regid=3")):
        try:
            with get(u) as r: t = r.read().decode("utf-8", "replace")
            out["sources"].append(dict(name=n, ok=True, size=len(t), look=re.sub(r"\s+", " ", re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", t, flags=re.S))[:900]))
        except Exception as e: out["sources"].append(dict(name=n, ok=False, error=f"{type(e).__name__}: {str(e)[:90]}"))
    b, v, fx = sd.load(); S["Rupees per dollar"] = fx; sh, _ = sd.shocks(b, fx); rng = np.random.default_rng(5); res = []
    lib = json.load(open("shock_library.json"))["shocks"]
    kind = lambda d: next((l["type"] for k, l in lib.items() if abs((pd.Timestamp(k)-pd.Timestamp(d)).days) <= 4), "unknown")
    groups = {"Oil jumps": sh[sh.z > 0], "Oil crashes": sh[sh.z < 0], "War or conflict shocks": sh[[kind(d) == "war" for d in sh.date]]}
    for n, x in S.items():
        lx = np.log(x) if n != "India VIX" else x
        for h in (5, 20, 60):
            f = (lx.shift(-h)-lx.shift(5))*(100 if n != "India VIX" else 1); f = f.dropna()      # from 5 days before the shock date (when the oil move began) to h days after
            for gname, g in groups.items():
                d = [t for t in pd.to_datetime(g.date) if t in f.index]
                if len(d) < 4: continue
                m = f[d].mean(); r = np.array([f.values[rng.integers(0, len(f), len(d))].mean() for _ in range(4000)])
                res.append(dict(market=n, days=h, group=gname, n=len(d), mean=round(float(m), 2), median=round(float(f[d].median()), 2), usual=round(float(f.mean()), 2), fell=int((f[d] < 0).sum()), p=round(float(np.mean(np.abs(r-f.mean()) >= abs(m-f.mean()))), 3)))
    out["study"] = res; k = [r for r in out["sources"] if r["name"] in S]
    # today against history
    out["now"] = {n: dict(last=round(float(x.iloc[-1]), 2), date=str(x.index[-1].date()), m1=round(100*float(x.iloc[-1]/x.iloc[-22]-1), 1), y1=round(100*float(x.iloc[-1]/x.iloc[-261]-1), 1), war=round(100*float(x.iloc[-1]/x[:"2026-02-27"].iloc[-1]-1), 1), low=round(100*float(x["2026-02-27":].min()/x[:"2026-02-27"].iloc[-1]-1), 1)) for n, x in S.items() if len(x) > 300}
    json.dump(out, open("docs/india_check.json", "w"), indent=1); print(len(S), "markets")
if __name__ == "__main__": main()
