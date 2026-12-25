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
    """Finished daily closes, dated in the exchange's own time zone. If the market is open now, today's price is kept apart in attrs["live"]."""
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(s)}?period1=0&period2={int(time.time())}&interval=1d"
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as f: r = json.load(f)["chart"]["result"][0]
    m = r["meta"]; tz = m.get("exchangeTimezoneName") or "UTC"; day = lambda t: pd.to_datetime(t, unit="s", utc=True).tz_convert(tz).normalize().tz_localize(None)
    x = pd.Series(r["indicators"]["quote"][0]["close"], day(r["timestamp"])).dropna(); x = x[~x.index.duplicated(keep="last")].sort_index()
    p, at, reg = m.get("regularMarketPrice"), m.get("regularMarketTime"), m.get("currentTradingPeriod", {}).get("regular", {}); now, live = time.time(), None
    if p and at:      # the daily list can miss the newest session, so fill it from the quote, but only once that session is over
        d = day(at)
        if reg.get("start", 0) <= now < reg.get("end", 0): x = x[x.index < day(int(now))]; live = float(p) if d == day(int(now)) else None
        elif d >= x.index[-1]: x[d] = float(p)
    x = x[x.index.dayofweek < 5]; x.attrs["live"] = live; x.attrs["live_day"] = day(int(now)); return x
def study(S, sh):
    """Change from 5 weekdays before the shock date, when the oil move began, to 20 weekdays after it, against every other day.
    'median' is the typical case, 'mean' is pulled about by a few extreme ones. 'after' is the median from the shock date only. World is cut to the Nifty's years so they compare."""
    rng = np.random.default_rng(5); out = []; H = 20
    for n, x in S.items():
        vix = n == "India VIX"; x = x[S["Nifty 50"].index[0]:] if n == "World" else x
        ch = lambda a: ((x.shift(-H)-x.shift(a)) if vix else 100*(x.shift(-H)/x.shift(a)-1)).dropna()
        f, aft = ch(5), ch(0)
        for g, k in (("up", sh[sh.z > 0]), ("down", sh[sh.z < 0])):
            d = [t for t in pd.to_datetime(k.date) if t in f.index]
            if len(d) < 5: continue
            m = float(f[d].mean()); r = np.array([f.values[rng.integers(0, len(f), len(d))].mean() for _ in range(4000)])
            out.append(dict(market=n, oil=g, n=len(d), mean=round(m, 1), median=round(float(f[d].median()), 1), usual=round(float(f.mean()), 1), usual_median=round(float(f.median()), 1),
                            after=round(float(aft[d].median()), 1), after_usual=round(float(aft.median()), 1), this_war=sum(t > pd.Timestamp(WAR) for t in d), fell=int((f[d] < 0).sum()),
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
        now.append(dict(name=n, last=round(float(x.iloc[-1]), 2), date=str(x.index[-1].date()), week=c(5), month=c(21), year=c(260), war=round(100*float(x.iloc[-1]/w-1), 1), worst=round(100*float((x[WAR:].max() if n in ("India VIX", "Rupee per dollar") else x[WAR:].min())/w-1), 1)))
    base = {n: [[str(k.date()), round(100*float(z/S[n][:WAR].iloc[-1]), 1)] for k, z in S[n]["2026-01-01":].resample("W-FRI").last().dropna().items()] for n in ("Nifty 50", "World")if n in S}
    both = pd.concat([np.log(S["Nifty 50"]).diff(), np.log(b).diff()], axis=1).dropna(); wk = both.resample("W").sum(); wk.columns = ["n", "o"]
    roll = wk.n.rolling(26).corr(wk.o).dropna()
    pr = both.copy(); pr.columns = ["n", "o"]; day = pr.iloc[-130:].corr().iloc[0, 1]; two = pr.resample("2W").sum().iloc[-13:].corr().iloc[0, 1]      # same six months, counted two other ways
    link = dict(lower_share=round(float((roll.iloc[:-1] <= roll.iloc[-1]).mean()), 3), lowest=round(float(roll.min()), 2), lowest_on=str(roll.idxmin().date()), daily=round(float(day), 2), fortnightly=round(float(two), 2), last26=round(float(wk.iloc[-26:].corr().iloc[0, 1]), 2), usual=round(float(wk.corr().iloc[0, 1]), 2))
    json.dump(dict(made=datetime.now(timezone.utc).isoformat(timespec="seconds"), now=now, since_war=base, oil_link=link, study=study(S, sh), tests=2*len(S), sources=src), open("docs/india.json", "w"), separators=(",", ":"), allow_nan=False)
    print(len(S), "markets saved", link)
if __name__ == "__main__": main()
