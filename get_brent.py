"""Daily Brent from the original source (US EIA, series RBRTE), because the convenient GitHub copy has missing days.
Tries EIA's spreadsheet, then FRED's copy of the same series. Saves data/brent.csv, which shock_desk.py uses first."""
import io, os, urllib.request
import pandas as pd
UA = {"User-Agent": "shock-desk research (github.com/hellen0605/shock-desk)"}
def fetch(u): return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60).read()
def eia():
    d = pd.read_excel(io.BytesIO(fetch("https://www.eia.gov/dnav/pet/hist_xls/RBRTEd.xls")), sheet_name="Data 1", skiprows=2)
    return pd.Series(pd.to_numeric(d.iloc[:, 1], errors="coerce").values, pd.to_datetime(d.iloc[:, 0], errors="coerce"))
def fred():
    d = pd.read_csv(io.BytesIO(fetch("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU")))
    return pd.Series(pd.to_numeric(d.iloc[:, 1], errors="coerce").values, pd.to_datetime(d.iloc[:, 0]))
def main():
    for name, f in (("EIA", eia), ("FRED", fred)):
        try:
            s = f(); s = s[s.index.notna()].dropna().sort_index(); s = s[~s.index.duplicated()]
            if len(s) < 9000 or (s <= 0).any(): raise RuntimeError(f"unexpected data: {len(s)} rows")
            os.makedirs("data", exist_ok=True); s.rename("Price").rename_axis("Date").to_csv("data/brent.csv")
            print(name, len(s), s.index[0].date(), s.index[-1].date()); return
        except Exception as e: print(name, "failed:", type(e).__name__, str(e)[:160])
    print("Using the GitHub copy")
if __name__ == "__main__": main()
