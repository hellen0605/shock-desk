"""Live pulse for the dashboard: markets, a daily split of the Nifty's move, and headlines with places. Saves docs/pulse.json.
Prices: Yahoo Finance's public chart service; only levels, changes and small rebased lines are saved. Headlines: publishers' own RSS feeds, title and link only."""
import html, json, re, time, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import numpy as np, pandas as pd
from india import yahoo
SYM = {"Nifty 50": "^NSEI", "Sensex": "^BSESN", "Banks": "^NSEBANK", "IT": "^CNXIT", "Auto": "^CNXAUTO", "Consumer goods": "^CNXFMCG", "Pharma": "^CNXPHARMA", "Metals": "^CNXMETAL", "Real estate": "^CNXREALTY",
       "Energy": "^CNXENERGY", "India VIX": "^INDIAVIX", "Rupee per dollar": "INR=X", "Gold": "GC=F", "US 10-year yield": "^TNX", "Dollar index": "DX-Y.NYB", "US S&P 500": "^GSPC",
       "Japan Nikkei": "^N225", "Korea Kospi": "^KS11", "Taiwan Taiex": "^TWII", "Hong Kong Hang Seng": "^HSI", "Shanghai": "000001.SS", "Oil fund": "BNO"}      # BNO follows Brent without monthly contract jumps; used only for changes
ASIA = ["Japan Nikkei", "Korea Kospi", "Taiwan Taiex", "Hong Kong Hang Seng"]
FEEDS = {"BBC World": "https://feeds.bbci.co.uk/news/world/rss.xml", "BBC Business": "https://feeds.bbci.co.uk/news/business/rss.xml", "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
         "The Hindu": "https://www.thehindu.com/business/feeder/default.rss", "Economic Times": "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms", "Mint": "https://www.livemint.com/rss/markets",
         "gCaptain": "https://gcaptain.com/feed/", "RBI": "https://rbi.org.in/pressreleases_rss.xml", "Hellenic Shipping News": "https://www.hellenicshippingnews.com/feed/"}      # PIB dropped on 27 Dec 2026: none of its items carries a date
PLACE = {"hormuz": (56.4, 26.6), "red sea": (38.5, 20), "bab el": (43.3, 12.6), "suez": (32.4, 30.4), "houthi": (44.2, 15.4), "yemen": (44.2, 15.4), "iran": (51.4, 35.7), "tehran": (51.4, 35.7), "israel": (34.9, 31.6), "gaza": (34.4, 31.4),
         "lebanon": (35.5, 33.9), "syria": (36.3, 33.5), "iraq": (44.4, 33.3), "kuwait": (47.9, 29.4), "saudi": (46.7, 24.7), "oman": (58.4, 23.6), "uae": (54.4, 24.4), "dubai": (55.3, 25.2), "qatar": (51.5, 25.3), "ukrain": (30.5, 50.4), "russia": (37.6, 55.7), "moscow": (37.6, 55.7),
         "china": (116.4, 39.9), "beijing": (116.4, 39.9), "taiwan": (121.5, 25), "south china sea": (114, 13), "japan": (139.7, 35.7), "korea": (127, 37.5), "pakistan": (73, 33.7), "bangladesh": (90.4, 23.8), "sri lanka": (79.9, 6.9), "nepal": (85.3, 27.7), "afghan": (69.2, 34.5),
         "venezuela": (-66.9, 10.5), "libya": (13.2, 32.9), "sudan": (32.5, 15.6), "nigeria": (7.5, 9.1), "opec": (16.4, 48.2), "federal reserve": (-77, 38.9), "fed ": (-77, 38.9), "trump": (-77, 38.9), "washington": (-77, 38.9), "tariff": (-77, 38.9), "european union": (4.4, 50.8), "turkey": (32.9, 39.9), "türkiye": (32.9, 39.9),
         "rbi": (72.8, 18.9), "sensex": (72.8, 18.9), "nifty": (72.8, 18.9), "mumbai": (72.8, 18.9), "india": (77.2, 28.6), "rupee": (72.8, 18.9)}
WORDS = {"war": r"\b(war|attack\w*|strike[sd]?|missiles?|drones?|troops|ceasefire|truce|hostage|naval|navy|mines?|military|killed)\b", "oil": r"\b(oil|crude|brent|opec\W?|gas|lng|tankers?|refiner\w+|hormuz|petrol|diesel)\b",
         "trade": r"\b(tariffs?|sanctions?|exports?|imports?|trade|shipping|ships?|vessels?|ports?|freight|chips?)\b", "money": r"\b(rbi|fed|federal reserve|rates?|inflation|bonds?|yields?|rupee|dollar|gdp)\b", "shares": r"\b(sensex|nifty|fiis?|fpis?|diis?|stock markets?|wall street|shares fall|shares rise|equities)\b"}
UA = {"User-Agent": "Mozilla/5.0 (shock-desk research; github.com/hellen0605/shock-desk)"}
def headlines():
    out, health = [], []
    for name, u in FEEDS.items():
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25) as f: raw = f.read(3_000_000)
            if b"<!ENTITY" in raw: raise ValueError("feed not accepted")
            n = undated = 0
            for it in ET.fromstring(raw).iter("item"):
                t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html.unescape(it.findtext("title") or ""))).strip()[:180]; k = (it.findtext("link") or "").strip(); d = it.findtext("pubDate")
                undated += not d
                if not t or not k.startswith("https://") or not d: continue
                try: at = parsedate_to_datetime(d)
                except Exception: continue
                at = at if at.tzinfo else at.replace(tzinfo=timezone.utc); age = (datetime.now(timezone.utc)-at).total_seconds()/3600
                low = " "+t.lower()+" "; tags = [w for w, p in WORDS.items() if re.search(p, low)]; pl = next((p for p in PLACE if re.search(r"\b"+re.escape(p.strip()), low)), None)
                n += 1
                if -1 <= age <= 72 and tags and (pl or "shares" in tags): out.append(dict(t=t, u=k, s=name, at=at.astimezone(timezone.utc).isoformat(timespec="minutes"), tags=tags, at_place=PLACE[pl] if pl else None))
            health.append(dict(name=name, ok=n > 0, n=n, undated=undated))
        except Exception as e: health.append(dict(name=name, ok=False, error=type(e).__name__+" "+str(getattr(e, "code", ""))))
    out.sort(key=lambda h: h["at"], reverse=True); keep, per, seen = [], {}, set()
    for h in out:
        key = " ".join(sorted(re.findall(r"[a-z]{4,}", h["t"].lower()))[:7])
        if key in seen or per.get(h["s"], 0) >= 9: continue
        seen.add(key); per[h["s"]] = per.get(h["s"], 0)+1; keep.append(h)
    return keep[:45], health
def brent_now():
    """The Brent contract about to lead, named by its month, so both days in a change belong to the same contract."""
    d = pd.Timestamp.now(); m = d+pd.DateOffset(months=3 if d.day >= 20 else 2); x = yahoo(f"BZ{'FGHJKMNQUVXZ'[m.month-1]}{m:%y}.NYM"); return x, f"{m:%B} delivery"
def split(S):
    """Each day's Nifty change against what the rest of the world would suggest: same-day Asia, and the US, oil and US yields from the session before.
    Weights come from the 250 sessions before that day, so a day never explains itself. What is left over is India's own story, or noise."""
    n = S["Nifty 50"]; r = lambda x: 100*x.pct_change(fill_method=None); D = n.index
    asia = pd.concat([r(S[a]) for a in ASIA if a in S], axis=1).mean(axis=1)
    def prev(x, diff=False):
        lv = x.reindex(x.index.union(D)).ffill().shift(1).reindex(D); return lv.diff() if diff else 100*lv.pct_change()
    X = pd.DataFrame({"Asia": asia.reindex(D).fillna(0), "United States": prev(S["US S&P 500"]), "Oil": prev(S["Oil fund"]), "US rates": 100*prev(S["US 10-year yield"], True)}); y = r(n)
    Z = X.join(y.rename("y")).dropna(); out = []
    for i in range(len(Z)-260, len(Z)):
        h = Z.iloc[i-250:i]; A = np.c_[np.ones(len(h)), h[X.columns]]; b, *_ = np.linalg.lstsq(A, h.y, rcond=None); res = h.y-A@b
        z = Z.iloc[i]; part = {c: round(float(b[k+1]*z[c]), 2) for k, c in enumerate(X.columns)}; own = float(z.y-b[1:]@z[X.columns].values)
        out.append(dict(date=str(Z.index[i].date()), move=round(float(z.y), 2), parts=part, own=round(own, 2), own_size=round(abs(own)/float(res.std()), 1), size=round(abs(float(z.y))/float(h.y.std()), 1), fits=round(100*float(1-res.var()/h.y.var()))))
    return out
def swap_test(S):
    """Idea 3: India is a shelter from the AI boom, so the Nifty moves opposite to Taiwan's chip-heavy market.
    'before' and 'then' describe the data that suggested the idea, up to 24 December 2026. Only sessions after that can test it.
    Pass rule, scored once: over the first 60 shared sessions after that date, a plain daily correlation of -0.30 or lower,
    which luck alone gives about 1 time in 100. Days when either market was shut are left out."""
    r = pd.concat([S["Nifty 50"], S["Taiwan Taiex"]], axis=1, join="inner").dropna().pct_change().dropna(); r.columns = ["n", "t"]; c = lambda z: round(float(z.n.corr(z.t)), 2)
    old, new = r[:"2026-12-24"], r["2026-12-25":]; k, j = old.iloc[-60:], old.iloc[-310:-60]; up = k[k.t >= .01]
    return dict(before=c(j), then=c(k), jumps=len(up), fell=int((up.n < 0).sum()), rose=int((up.n > 0).sum()), new=min(len(new), 60), new_link=c(new.iloc[:60]) if len(new) >= 10 else None, verdict=("pass" if c(new.iloc[:60]) <= -.3 else "fail") if len(new) >= 60 else "waiting")
def main():
    S, src = {}, []
    for n, s in SYM.items():
        for k in range(2):
            try: S[n] = yahoo(s); src.append(dict(name=n, ok=True, through=str(S[n].index[-1].date()))); break
            except Exception as e:
                if k: src.append(dict(name=n, ok=False, error=type(e).__name__))
                time.sleep(2)
        time.sleep(.4)
    try: S["Brent oil"], cn = brent_now(); src.append(dict(name="Brent oil", ok=True, through=str(S["Brent oil"].index[-1].date())))
    except Exception as e: cn = None; src.append(dict(name="Brent oil", ok=False, error=type(e).__name__))
    tiles = []
    for n, x in S.items():
        if n == "Oil fund" or len(x) < 30: continue
        w = x.attrs.get("live"); x = pd.concat([x, pd.Series([w], [x.attrs["live_day"]])]) if w else x      # an open market shows its price so far
        p = lambda k: float(x.iloc[-1]/x.iloc[-1-k]-1)*100; q = n == "US 10-year yield"; v = 100*x.pct_change().iloc[-251:-1].std(); y = x.iloc[-30:]
        tiles.append(dict(name=n, last=round(float(x.iloc[-1]), 2), date=str(x.index[-1].date()), open=bool(w), day=round(float(x.iloc[-1]-x.iloc[-2]), 2) if q else round(p(1), 2), week=round(p(5), 1), month=round(p(21), 1), size=round(abs(p(1))/float(v), 1), points=q, note=cn if n == "Brent oil" else None,
                          line=[round(float(100*a/y.iloc[0]), 1) for a in y]))
    H, hs = headlines(); every = split(S); days = every[-60:]; big = sorted(every, key=lambda d: d["move"])[:8]+sorted(every, key=lambda d: -d["move"])[:4]
    try: swap = swap_test(S)
    except Exception as e: swap = dict(error=type(e).__name__)
    al = [dict(name=t["name"], day=t["day"], size=t["size"], date=t["date"], open=t["open"]) for t in tiles if t["name"] in ("Nifty 50", "Brent oil", "Rupee per dollar", "India VIX") and t["size"] >= 2]
    json.dump(dict(made=datetime.now(timezone.utc).isoformat(timespec="seconds"), tiles=tiles, days=days, big=big, swap=swap, alerts=al, news=H, sources=src, feeds=hs), open("docs/pulse.json", "w"), separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    print(len(tiles), "markets", len(H), "headlines", [h for h in hs if not h["ok"]], swap)
if __name__ == "__main__": main()
