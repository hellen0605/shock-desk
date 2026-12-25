"""One-off check of which public 'who bought, who sold' sources this job can read. Plain requests only; a refusal is recorded and left alone."""
import json, urllib.request
UA = {"User-Agent": "Mozilla/5.0 (shock-desk research; github.com/hellen0605/shock-desk)", "Accept": "*/*"}
A = "https://nsearchives.nseindia.com/content/"
U = {"participant_oi_24dec": A+"nsccl/fao_participant_oi_24122026.csv", "participant_oi_19mar": A+"nsccl/fao_participant_oi_19032026.csv", "participant_oi_18mar": A+"nsccl/fao_participant_oi_18032026.csv", "participant_vol_24dec": A+"nsccl/fao_participant_vol_24122026.csv",
     "bulk": A+"equities/bulk.csv", "block": A+"equities/block.csv", "nse_fiidii": "https://www.nseindia.com/api/fiidiiTradeReact",
     "nsdl_latest": "https://www.fpi.nsdl.co.in/web/Reports/Latest.aspx", "nsdl_monthly": "https://www.fpi.nsdl.co.in/web/Reports/Monthly.aspx", "nsdl_sector": "https://www.fpi.nsdl.co.in/web/Reports/FPI_Fortnightly_Selection.aspx",
     "sebi_fpi": "https://www.sebi.gov.in/statistics/fpi-investment.html", "sebi_mf": "https://www.sebi.gov.in/statistics/mutual-fund/deployment-of-funds-by-all-mutual-funds.html", "bse_bulk": "https://www.bseindia.com/markets/equity/EQReports/bulk_deals.aspx",
     "cdsl_fpi": "https://www.cdslindia.com/Publications/FIIDailyData.aspx", "amfi": "https://portal.amfiindia.com/spages/NAVAll.txt"}
out = {}
for k, u in U.items():
    try:
        with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=25) as f:
            b = f.read(400_000); out[k] = dict(status=f.status, type=f.headers.get("content-type"), size=len(b), head=b[:1500].decode("utf-8", "replace"))
    except Exception as e: out[k] = dict(error=f"{type(e).__name__} {getattr(e, 'code', '')} {str(e)[:80]}")
json.dump(out, open("data/flows_probe.json", "w"), indent=1, ensure_ascii=False)
