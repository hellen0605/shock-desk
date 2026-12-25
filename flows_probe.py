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
for k, u in {"latest": N+"Reports/Latest.aspx", "monthly": N+"Reports/Monthly.aspx", "yearwise": N+"Reports/Yearwise.aspx?RptType=6", "msei": "https://www.msei.in/downloads/equity-reports/fii-dii-activities", "sebi_mf": "https://www.sebi.gov.in/statistics/mutual-fund/deployment-of-funds-by-all-mutual-funds.html",
             "bse_part": "https://www.bseindia.com/markets/Derivatives/DeriReports/DeriMarketDisclosures.aspx", "sel": N+"Reports/FPI_Fortnightly_Selection.aspx"}.items():
    try:
        t = get(u); out[k] = dict(size=len(t), rows=rows(t)[:70], links=sorted(set(re.findall(r"""(?:href|value)=["']([^"']*(?:ortnight|StaticReports|2026)[^"']*)""", t)))[:40])
        if k == "sel": out[k]["options"] = re.findall(r"<option[^>]*value=\"([^\"]*)\"[^>]*>([^<]*)", t)[:12]
    except Exception as e: out[k] = dict(error=f"{type(e).__name__} {str(e)[:90]}")
json.dump(out, open("data/flows_probe.json", "w"), indent=0, ensure_ascii=False)
