"""Who bought, who sold. Saves docs/flows.json.
Daily: foreign (FII/FPI) and domestic (DII) funds, all exchanges combined, from the Metropolitan Stock Exchange of India's public page. Rows are only ever added to data/flows.csv.
Every fortnight: foreign funds' net buying of shares by sector, from NSDL, kept in data/fpi_sectors.csv.
Every share sold has a buyer, so what the two fund groups do not explain is everyone else: small investors, brokers' own books, companies and owners."""
import csv, html, json, os, re, time, urllib.request
from datetime import datetime, timezone
UA = {"User-Agent": "Mozilla/5.0 (shock-desk research; github.com/hellen0605/shock-desk)"}
MSE = "https://www.msei.in/downloads/equity-reports/fii-dii-activities"; NSDL = "https://www.fpi.nsdl.co.in/web/"
DAY, SEC = "data/flows.csv", "data/fpi_sectors.csv"; KEEP = 48
MON = dict(jan=1, feb=2, mar=3, apr=4, may=5, jun=6, jul=7, aug=8, sep=9, oct=10, nov=11, dec=12)
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=45) as f: return f.read(3_000_000).decode("utf-8", "replace")
def rows(t):
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S | re.I):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S | re.I)]
        if any(c): yield c
num = lambda s: float(s.replace(",", "").replace("(", "-").replace(")", "")) if s and s not in "-" else 0.0
def read(p): return list(csv.DictReader(open(p, encoding="utf-8"))) if os.path.exists(p) else []
def add(p, head, new):
    first = not os.path.exists(p)
    with open(p, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, head, lineterminator="\n")
        if first: w.writeheader()
        w.writerows(new)
def daily():
    g = {}
    for c in rows(get(MSE)):
        if len(c) == 5 and re.match(r"\d\d-[A-Za-z]{3}-\d{4}$", c[1]):
            buy, sell, net = map(num, c[2:]); assert abs(buy-sell-net) < .05, "buy minus sell does not equal net"
            g[c[0][:3]] = (datetime.strptime(c[1], "%d-%b-%Y").date().isoformat(), net)
    (a, f), (b, d) = g["FII"], g["DII"]; assert a == b, "dates differ"; assert abs(f) < 2e5 and abs(d) < 2e5
    if a not in {r["date"] for r in read(DAY)}: add(DAY, ["date", "fii_net_crore", "dii_net_crore", "source", "added_at"], [dict(date=a, fii_net_crore=f, dii_net_crore=d, source=MSE, added_at=datetime.now(timezone.utc).date().isoformat())])
    return a
def sectors():
    have = {r["to"] for r in read(SEC)}; opts = re.findall(r'<option[^>]*value="~/([^"]*FIIInvestSector_([A-Za-z]+)(\d\d)(\d{4})\.html)"', get(NSDL+"Reports/FPI_Fortnightly_Selection.aspx"))[:KEEP]; got = 0
    assert opts, "no fortnights listed"; newest = opts[0]
    for path, m, d, y in reversed(opts):
        to = f"{y}-{MON[m[:3].lower()]:02d}-{d}"
        if to in have and (path, m, d, y) != newest: continue      # the newest page is read again each time, to check the saved copy
        T = [c for c in rows(get(NSDL+path))]; head = next(c for c in T if any("AUC as on" in x for x in c)); assert "Net Investment" in head[4], head      # block 5 of 8 is this fortnight in rupees, shares first
        sub = next(c for c in T if c[0] == "Sr. No."); unit = next(c for c in T if "IN INR Cr." in c)
        assert len(sub) == 98 and sub[50] == sub[74] == "Equity" and unit[6] == unit[8] == "IN INR Cr.", f"columns moved: {len(sub)}"
        assert f"-{d}, {y}" in head[4] and f"{d}, {y}" in head[5] and m[:3].lower() in head[4].lower(), "wrong period"
        new = [dict(to=to, sector=re.sub(r"\s+", " ", c[1]), net_crore=int(num(c[50])), held_crore=int(num(c[74]))) for c in T if len(c) > 80 and c[0].isdigit()]
        tot = next((c for c in T if len(c) > 80 and any("total" in x.lower() for x in c[:2])), None)
        assert tot, "no total row"; assert abs(sum(r["net_crore"] for r in new)-num(tot[50])) <= 60, (to, sum(r["net_crore"] for r in new), tot[50])
        assert len(new) >= 20, (to, len(new))
        if to in have:
            old = {r["sector"]: r["net_crore"] for r in read(SEC) if r["to"] == to}; assert old == {r["sector"]: str(r["net_crore"]) for r in new}, f"{to} no longer matches the saved copy"; continue
        add(SEC, ["to", "sector", "net_crore", "held_crore"], new); got += 1; time.sleep(1.2)
    return got
def month():
    """This month's foreign money in shares: bought on the market, and put into new issues. NSDL dates trades by the day they are reported, usually the next working day."""
    day = kind = None; ex = pr = 0.0
    for c in rows(get(NSDL+"Reports/Monthly.aspx")):
        if re.match(r"\d\d-[A-Za-z]{3}-\d{4}$", c[0]): day, kind, c = c[0], c[1], c[1:]
        elif c[0] in ("Equity", "Hybrid") or c[0].startswith("Debt-") or c[0] in ("Mutual Funds", "AIFs"): kind = c[0]
        if day and kind == "Equity" and "Equity schemes" not in c:
            if c[0] == "Equity" and c[1] == "Stock Exchange": ex += num(c[4])
            elif c[0].startswith("Primary market"): pr += num(c[3])
    assert day, "no daily rows"; name = datetime.strptime(day, "%d-%b-%Y").strftime("%B")
    year = [x for c in rows(get(NSDL+"Reports/Yearwise.aspx?RptType=6")) for x in c]; k = [i for i, x in enumerate(year) if x.strip(" *").lower() == name.lower()]; assert k, ("no month in the yearly table", [x for x in year if name[:3] in x][:5]); said = num(year[k[-1]+1])      # NSDL's own month total, as a second count
    assert abs(said-ex-pr) <= 60, f"daily rows give {ex+pr:.0f}, the yearly table says {said:.0f}"; return dict(yearly_table=round(said), through=datetime.strptime(day, "%d-%b-%Y").date().isoformat(), market=round(ex), new_issues=round(pr))
def main():
    src, mon = [], None
    for n, f in (("Daily foreign and domestic funds, MSE", daily), ("Foreign buying by sector, NSDL", sectors)):
        try: src.append(dict(name=n, ok=True, note=str(f())))
        except Exception as e: src.append(dict(name=n, ok=False, error=f"{type(e).__name__} {str(e)[:120]}"))
    try: mon = month(); src.append(dict(name="Foreign buying this month, NSDL", ok=True, note=str(mon)))
    except Exception as e: src.append(dict(name="Foreign buying this month, NSDL", ok=False, error=f"{type(e).__name__} {str(e)[:120]}"))
    D = sorted(read(DAY), key=lambda r: r["date"]); P = {}
    for r in read(SEC): P.setdefault(r["to"], {})[r["sector"]] = [int(r["net_crore"]), int(r["held_crore"])]
    v = lambda x: round(float(x), 2) if x not in ("", None) else None
    json.dump(dict(made=datetime.now(timezone.utc).isoformat(timespec="seconds"), days=[dict(date=r["date"], fii=v(r["fii_net_crore"]), dii=v(r["dii_net_crore"])) for r in D][-250:],
                   month=mon, fortnights=[dict(to=t, sectors=[dict(n=s, net=a, held=b) for s, (a, b) in sorted(P[t].items(), key=lambda z: -z[1][0])]) for t in sorted(P)], sources=src), open("docs/flows.json", "w"), separators=(",", ":"), ensure_ascii=False)
    print(src, len(D), len(P))
if __name__ == "__main__": main()
