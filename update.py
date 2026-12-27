"""Daily job: fetch free data, log a forecast, settle old ones, write docs/data.json for the page.
Logs are append-only. A source that fails is reported on the page and never stops the others."""
import csv, json, os, sys, time, urllib.parse, urllib.request
from datetime import date, datetime, timezone
import numpy as np, pandas as pd
import shock_desk as sd

NOW = datetime.now(timezone.utc)
FC, OUT, SEEN, HZ = "data/forecasts.csv", "data/outcomes.csv", "data/seen.csv", "data/hormuz.csv"
MAX_LAG = 5          # days; with older prices the "future" has already happened, so no forecast is logged
SRC = []

def rows(p):
    return list(csv.DictReader(open(p))) if os.path.exists(p) else []
def add(p, new):
    if not new: return
    first = not os.path.exists(p)
    with open(p, "a", newline="") as f:
        w = csv.DictWriter(f, new[0].keys(), lineterminator="\n")
        if first: w.writeheader()
        w.writerows(new)
def source(name, through=None, error=None, limit=10):
    lag = (NOW.date()-through).days if through else None
    SRC.append(dict(name=name, through=str(through) if through else None, lag_days=lag, limit=limit,
                    ok=error is None and lag is not None and lag <= limit, error=error))
def grab(fn, tries=3):
    for i in range(tries):
        try: return fn()
        except Exception as e:
            err = e
            if i < tries-1: time.sleep(20*(i+1) if "PORTWATCH_FAST" not in os.environ else 0)
    raise err

def remember(name, s):
    """Keep what we saw and WHEN we saw it, so later tests cannot peek at revised data."""
    old = {}
    for r in rows(SEEN): old[(r["series"], r["date"])] = r["value"]
    add(SEEN, [dict(seen_at=NOW.isoformat(timespec="seconds"), series=name, date=str(d.date()), value=f"{v:g}")
               for d, v in s.iloc[-10:].items() if old.get((name, str(d.date()))) != f"{v:g}"])

def hormuz():
    base = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query?"
    out, off = [], 0
    while True:
        q = dict(where="portname='Strait of Hormuz'", outFields="date,n_total,n_tanker", orderByFields="date ASC",
                 resultOffset=off, resultRecordCount=1000, returnGeometry="false", f="json")
        with urllib.request.urlopen(base+urllib.parse.urlencode(q), timeout=60) as r: j = json.load(r)
        if "error" in j: raise RuntimeError(f"PortWatch error {j['error'].get('code')}")
        got = [f["attributes"] for f in j.get("features", [])]
        out += got; off += len(got)
        if not got or not j.get("exceededTransferLimit"): break
    if not out: raise RuntimeError("PortWatch returned no rows")
    d = pd.DataFrame(out)
    num = pd.to_numeric(d.date, errors="coerce")
    d["date"] = pd.to_datetime(num, unit="ms") if num.notna().all() else pd.to_datetime(d.date)
    return d.set_index("date").sort_index()

def hormuz_view(d):
    last = d.index[-1]; b = d["2022":"2023"].n_total
    m = d.n_total["2025":].resample("MS").mean()
    return dict(through=str(last.date()), recent=round(float(d.n_total.iloc[-7:].mean()), 1), days=min(7, len(d)),
                normal=round(float(b.mean()), 1) if len(b) > 300 else None, normal_note="2022 to 2023 average, same source",
                months=[[k.strftime("%Y-%m"), round(float(v), 1)] for k, v in m.dropna().items()])

SUP = dict(lost="Oil really stopped flowing", feared="A loss was feared", cut="Producers cut, or hinted at it", tight="Stocks ran low",
           none="Demand worries", more="Too much oil", eased="A war fear faded")
def library(s, b):
    """Attach the sourced cause to each shock (matched within 4 days) and count outcomes by kind of cause."""
    L = json.load(open("shock_library.json"))["shocks"]; out = []
    for r in json.loads(s.astype({"date": str}).round(2).to_json(orient="records")):
        t = pd.Timestamp(r["date"]); i = b.index.get_loc(t)
        k = [d for d in L if abs((pd.Timestamp(d)-t).days) <= 4]
        r["level"] = round(float(b.iloc[i-5]/b.iloc[max(0, i-255):i-5].mean()), 2)      # price before the shock against its past year
        r["lib"] = L[min(k, key=lambda d: abs((pd.Timestamp(d)-t).days))] if k else None; out.append(r)
    pat = []
    for c, name in SUP.items():
        g = [r for r in out if r["lib"] and r["lib"]["supply"] == c and r["path"] != "open" and not r["lib"].get("overtaken") and not r["lib"].get("disputed")]
        if g: pat.append(dict(code=c, name=name, lasted=sum(r["path"] == "lasted" for r in g), n=len(g)))
    return out, sorted(pat, key=lambda p: -p["n"])

def main():
    os.makedirs("data", exist_ok=True); os.makedirs("docs", exist_ok=True)
    b, v, fx = grab(sd.load); raw = sd.raw_brent(); raw = raw[raw.index.dayofweek < 5]
    for n, s, lim in (("Brent oil price", raw, 10), ("VIX fear gauge", v, 7), ("Rupee per dollar", fx, 14)):
        source(n, s.index[-1].date(), limit=lim); remember(n, s)
    hv = None
    try:
        h = grab(hormuz); h.to_csv(HZ); hv = hormuz_view(h); source("Hormuz ship traffic", h.index[-1].date(), limit=12)
    except Exception as e:
        h = None      # the source is down or busy: show the last saved count with its own date, and still report the error
        try: h = pd.read_csv(HZ, index_col=0, parse_dates=True); hv = hormuz_view(h)
        except Exception: hv = None
        source("Hormuz ship traffic", h.index[-1].date() if hv else None, error=f"{type(e).__name__}: {str(e)[:90]}", limit=12)

    # model: past swings + VIX, exactly the version that won the replay test
    X, y = sd.table(b, {"vix": np.log(v)}, "1990-01-01")
    H = ["rv5", "rv22", "rv66"]; K = H+["vix"]
    o = sd.walk(X, y, {"history": H, "model": K}, 2005)
    q = (o.y-o.model).quantile([.1, .9]).values
    tr = X.join(y).dropna(); x = X[K].dropna().iloc[[-1]]; p = float(sd.pred(sd.fit(tr[K], tr.y), x)[0])
    d0 = x.index[0]; ex = lambda z: round(float(np.exp(z)), 2)
    now = dict(data_date=str(d0.date()), forecast=ex(p), lo80=ex(p+q[0]), hi80=ex(p+q[1]), no_change=ex(x.rv22.iloc[0]),
               usual=ex(tr.y.median()))
    # one forecast per five trading days, so results never overlap
    F = rows(FC); pos = raw.index.get_loc(d0); lag = (NOW.date()-d0.date()).days
    lastp = raw.index.get_loc(pd.Timestamp(F[-1]["data_date"])) if F else -99
    if pos-lastp >= 5 and lag <= MAX_LAG:
        add(FC, [dict(id=f"brent-{d0.date()}", made_at=NOW.isoformat(timespec="seconds"), lag_days=lag, **now)]); F = rows(FC)
    done = {r["id"] for r in rows(OUT)}; r = np.log(raw).diff()      # settle on the next five real prices
    for f in F:
        i = raw.index.get_loc(pd.Timestamp(f["data_date"]))
        if f["id"] in done or i+5 >= len(raw): continue
        a = max(float(np.sqrt((r.iloc[i+1:i+6]**2).mean()*252)*100), 1.0)
        e = lambda k: round((np.log(float(f[k]))-np.log(a))**2, 4)
        add(OUT, [dict(id=f["id"], settled_at=NOW.isoformat(timespec="seconds"), actual=round(a, 2), err_model=e("forecast"),
                       err_no_change=e("no_change"), in_range=int(float(f["lo80"]) <= a <= float(f["hi80"])))])
    O = {r["id"]: r for r in rows(OUT)}
    e = o[["no_change", "history", "model"]].sub(o.y, axis=0)**2
    s, _ = sd.shocks(b, fx); sh, pat = library(s, b); wk = b.resample("W").last().dropna()
    data = dict(updated=NOW.isoformat(timespec="seconds"), run_by=os.environ.get("GITHUB_ACTOR") and "GitHub Actions" or "test run",
        sources=SRC, price=dict(last=float(b.iloc[-1]), date=str(b.index[-1].date()), month_ago=float(b.iloc[-22])),
        now=now, hormuz=hv, weekly=[[str(k.date()), float(x)] for k, x in wk.items()],
        daily=[[str(k.date()), float(x)] for k, x in raw.iloc[-260:].items()],
        shocks=sh, patterns=pat, supply_names=SUP,
        replay=dict(weeks=len(o), first=2005, cut=round(100*(1-e.model.mean()/e.no_change.mean()), 1),
                    in_range=round(100*float(((o.y >= o.model+q[0]) & (o.y <= o.model+q[1])).mean()))),
        log=[{**f, **O.get(f["id"], {})} for f in F][::-1][:60],
        live=dict(settled=len(O), err_model=float(np.mean([float(r["err_model"]) for r in O.values()])) if O else None,
                  err_no_change=float(np.mean([float(r["err_no_change"]) for r in O.values()])) if O else None,
                  in_range=sum(int(r["in_range"]) for r in O.values())))
    json.dump(data, open("docs/data.json", "w"), separators=(",", ":"), allow_nan=False)
    st = dict(updated=data["updated"], sources=SRC, now=now, hormuz=hv and {k: hv[k] for k in ("through", "recent", "normal")},
              forecasts=len(F), settled=len(O))
    json.dump(st, open("docs/status.json", "w"), indent=1); print(json.dumps(st, indent=1))

if __name__ == "__main__": main()
