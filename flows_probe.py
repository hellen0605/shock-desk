"""One-off: read the table layout of the public fund flow pages that answered. Plain requests only."""
import html, json, re, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (shock-desk research; github.com/hellen0605/shock-desk)"}
N = "https://www.fpi.nsdl.co.in/web/"
def get(u):
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=40) as f: return f.read(3_000_000).decode("utf-8", "replace")
def rows(t):
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S | re.I):
        c = [re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", x))).strip() for x in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S | re.I)]
        if any(c): out.append([x[:60] for x in c][:40])
    return out
out = {}
for k in ("Dec152026", "Mar312026", "Mar152026", "Jan152025"):
    try: t = get(N+f"StaticReports/Fortnightly_Sector_wise_FII_Investment_Data/FIIInvestSector_{k}.html"); r = rows(t); out[k] = dict(size=len(t), rows=r[:9]+r[-4:], n=len(r), widths=[len(x) for x in r], spans=re.findall(r"<t[dh][^>]*(?:colspan|rowspan)[^>]*>", t)[:20])
    except Exception as e: out[k] = dict(error=f"{type(e).__name__} {str(e)[:90]}")
t = get(N+"Reports/FPI_Fortnightly_Selection.aspx"); out["options"] = re.findall(r"<option[^>]*value=\"([^\"]*)\"[^>]*>([^<]*)", t)[:60]
json.dump(out, open("data/flows_probe.json", "w"), indent=0, ensure_ascii=False)
