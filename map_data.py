"""Builds docs/map.json for the interactive map: ship traffic at 28 straits (IMF PortWatch), news risk for 44 countries
(Caldara and Iacoviello GPR index) and monthly oil prices. A source that fails keeps its last saved copy."""
import csv, json, os, urllib.parse, urllib.request
from datetime import datetime, timedelta, timezone
import numpy as np, pandas as pd
import shock_desk as sd
from update import grab
from gpr_test2 import load as load_gpr

API = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/Daily_Chokepoints_Data/FeatureServer/0/query"
ST = {1:("Suez Canal",32.35,30.5),2:("Panama Canal",-79.7,9.1),3:("Bosporus Strait",29.05,41.1),4:("Bab el-Mandeb Strait",43.35,12.6),5:("Malacca Strait",101.2,2.6),
 6:("Strait of Hormuz",56.4,26.5),7:("Cape of Good Hope",18.5,-35.5),8:("Gibraltar Strait",-5.6,35.95),9:("Dover Strait",1.5,51),10:("Oresund Strait",12.7,55.8),11:("Taiwan Strait",119.5,24.3),
 12:("Korea Strait",129.3,34.6),13:("Tsugaru Strait",140.7,41.4),14:("Luzon Strait",121.2,20.5),15:("Lombok Strait",115.75,-8.6),16:("Ombai Strait",125.1,-8.5),17:("Bohai Strait",120.9,38.4),
 18:("Torres Strait",142.2,-10.3),19:("Sunda Strait",105.6,-6),20:("Makassar Strait",118,-1.5),21:("Magellan Strait",-70.5,-53.5),22:("Yucatan Channel",-85.8,21.8),23:("Windward Passage",-73.9,20),
 24:("Mona Passage",-67.8,18.4),25:("Balabac Strait",117.2,7.7),26:("Bering Strait",-169,65.8),27:("Mindoro Strait",120.4,12.9),28:("Kerch Strait",36.55,45.25)}
# marker positions: capital cities
CO = dict(ARG=("Argentina",-58.4,-34.6),AUS=("Australia",149.1,-35.3),BEL=("Belgium",4.4,50.8),BRA=("Brazil",-47.9,-15.8),CAN=("Canada",-75.7,45.4),CHE=("Switzerland",7.4,46.9),CHL=("Chile",-70.7,-33.4),
 CHN=("China",116.4,39.9),COL=("Colombia",-74.1,4.7),DEU=("Germany",13.4,52.5),DNK=("Denmark",12.6,55.7),EGY=("Egypt",31.2,30),ESP=("Spain",-3.7,40.4),FIN=("Finland",24.9,60.2),FRA=("France",2.35,48.9),
 GBR=("United Kingdom",-.1,51.5),HKG=("Hong Kong",114.2,22.3),HUN=("Hungary",19,47.5),IDN=("Indonesia",106.8,-6.2),IND=("India",77.2,28.6),ISR=("Israel",34.9,31.9),ITA=("Italy",12.5,41.9),JPN=("Japan",139.7,35.7),
 KOR=("South Korea",127,37.6),MEX=("Mexico",-99.1,19.4),MYS=("Malaysia",101.7,3.1),NLD=("Netherlands",4.9,52.4),NOR=("Norway",10.75,59.9),PER=("Peru",-77,-12),PHL=("Philippines",121,14.6),POL=("Poland",21,52.2),
 PRT=("Portugal",-9.1,38.7),RUS=("Russia",37.6,55.75),SAU=("Saudi Arabia",46.7,24.7),SWE=("Sweden",18.1,59.3),THA=("Thailand",100.5,13.75),TUN=("Tunisia",10.2,36.8),TUR=("Turkey",32.9,39.9),TWN=("Taiwan",121.6,25),
 UKR=("Ukraine",30.5,50.45),USA=("United States",-77,38.9),VEN=("Venezuela",-66.9,10.5),VNM=("Vietnam",105.8,21),ZAF=("South Africa",28.2,-25.7))

def query(**q):
    out, off = [], 0
    while True:
        p = dict(q, f="json", returnGeometry="false", resultOffset=off, resultRecordCount=1000)
        with urllib.request.urlopen(API+"?"+urllib.parse.urlencode(p), timeout=90) as r: j = json.load(r)
        if "error" in j: raise RuntimeError(f"PortWatch error {j['error'].get('code')}: {str(j['error'].get('message'))[:80]}")
        got = [f["attributes"] for f in j.get("features", [])]; out += got; off += len(got)
        if not got or not j.get("exceededTransferLimit"): return out

def straits():
    st = [dict(statisticType="avg", onStatisticField=c, outStatisticFieldName=n) for c, n in (("n_total", "ships"), ("n_tanker", "tankers"))]
    m = pd.DataFrame(query(where="year>=2019", groupByFieldsForStatistics="portid,year,month", outStatistics=json.dumps(st), orderByFields="portid,year,month"))
    since = (datetime.now(timezone.utc)-timedelta(days=24)).strftime("timestamp '%Y-%m-%d 00:00:00'")
    d = pd.DataFrame(query(where=f"date >= {since}", outFields="portid,year,month,day,n_total,n_tanker", orderByFields="ObjectId"))
    if m.portid.nunique() < 25 or len(m) < 2000 or d.empty: raise RuntimeError(f"too little strait data: {m.portid.nunique()} straits, {len(m)} months")
    m["month"] = m.year.astype(int).astype(str)+"-"+m.month.astype(int).astype(str).str.zfill(2)
    d["date"] = pd.to_datetime(d[["year", "month", "day"]].astype(int))
    r = d[d.date > d.date.max()-pd.Timedelta(days=7)].groupby("portid")[["n_total", "n_tanker"]].mean()
    m[["portid", "month", "ships", "tankers"]].round(2).to_csv("data/straits.csv", index=False)
    r.assign(through=str(d.date.max().date())).round(2).to_csv("data/straits_recent.csv", index_label="portid")

def main():
    src = []
    def step(name, fn, file):
        err = None
        try: grab(fn, 2)
        except Exception as e: err = f"{type(e).__name__}: {str(e)[:140]}"; print(name, err)
        src.append(dict(name=name, ok=err is None, error=err, have=os.path.exists(file)))
    step("Ship traffic at 28 straits", straits, "data/straits.csv")
    step("News risk by country", lambda: load_gpr()[0].to_csv("data/gpr_countries.csv", index_label="month"), "data/gpr_countries.csv")
    b = sd.get("brent"); b = pd.Series(b.Price.values, pd.to_datetime(b.Date)).dropna().resample("MS").mean()["1988":]
    months = [k.strftime("%Y-%m") for k in b.index]; num = lambda x: None if x is None or pd.isna(x) else round(float(x), 2)
    S = []
    if os.path.exists("data/straits.csv"):
        m = pd.read_csv("data/straits.csv").pivot(index="month", columns="portid"); r = pd.read_csv("data/straits_recent.csv").set_index("portid")
        w = [x for x in months if x >= "2019-01"]
        for i, (n, lon, lat) in ST.items():
            k = f"chokepoint{i}"
            if k not in m["ships"]: continue
            s, t = m["ships"][k], m["tankers"][k]; q = r.loc[k] if k in r.index else None
            S.append(dict(id=n.lower().replace(" ", "-"), name=n, lon=lon, lat=lat, normal=num(s["2022-01":"2023-12"].mean()), ships=[num(s.get(x)) for x in w], tankers=[num(t.get(x)) for x in w],
                          recent=None if q is None else num(q.n_total), recent_tankers=None if q is None else num(q.n_tanker), through=None if q is None else q.through))
    C = []
    if os.path.exists("data/gpr_countries.csv"):
        g = pd.read_csv("data/gpr_countries.csv", parse_dates=["month"]).set_index("month"); g.index = g.index.strftime("%Y-%m")
        for c, (n, lon, lat) in CO.items():
            s = g.get("GPRC_"+c)
            if s is not None: C.append(dict(id=n.lower().replace(" ", "-"), name=n, lon=lon, lat=lat, usual=num(s["1985-01":"2019-12"].mean()), risk=[num(s.get(x)) for x in months]))
    out = dict(made=datetime.now(timezone.utc).isoformat(timespec="seconds"), months=months, ships_from="2019-01", brent=[num(x) for x in b], straits=S, countries=C, sources=src)
    json.dump(out, open("docs/map.json", "w"), separators=(",", ":"), allow_nan=False)
    print(len(S), "straits,", len(C), "countries,", len(months), "months"); print(src)
if __name__ == "__main__": main()
