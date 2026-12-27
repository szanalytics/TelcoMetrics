"""
TelcoMetrics - Stage 1: build the database.

Run from the TelcoMetrics folder:   python script/build_database.py

It reads the untouched files in 'raw data', reshapes them into tidy tables,
and writes database/telcometrics.db plus CSV copies in 'processed data'.
Raw files are never changed, so you can re-run this at any time.
"""
import io, re, sqlite3, zipfile
from pathlib import Path
import openpyxl
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
SUBS = ROOT / "raw data" / "PTA" / "Subscribers"
TARIFFS = ROOT / "raw data" / "PTA" / "Tarrifs"
OUT = ROOT / "processed data"
DB = ROOT / "database" / "telcometrics.db"

# (file, metric, unit, name of the column that the other headers represent)
FILES = [
    ("cellular/annual/annual-mobile-cellular-s.csv", "mobile_subscribers", "subscribers"),
    ("cellular/monthly/monthly-mobile-cellular.csv", "mobile_subscribers", "subscribers"),
    # The "(1)" files are NOT duplicates: they are subscribers in AJK & Gilgit-Baltistan, in millions.
    ("cellular/annual/annual-mobile-cellular-s (1).csv", "mobile_subscribers_ajk_gb", "million subscribers"),
    ("cellular/monthly/monthly-mobile-cellular (1).csv", "mobile_subscribers_ajk_gb", "million subscribers"),
    ("NGMS/annual/annual-ngms-subscribers.csv", "mobile_broadband_subscribers", "subscribers"),
    ("NGMS/monthly/monthly-ngms-subscribers.csv", "mobile_broadband_subscribers", "subscribers"),
    ("NGMS/annual/annual-ngms-penetration.csv", "mobile_broadband_penetration", "percent"),
    ("NGMS/monthly/monthly-ngms-penetration.csv", "mobile_broadband_penetration", "percent"),
    ("broadband/Annually/annual-broadband-subscri.csv", "broadband_subscribers_by_tech", "subscribers"),
    ("broadband/Monthly/monthly-broadband-subscr.csv", "broadband_subscribers_by_tech", "subscribers"),
    ("broadband/Annually/annual-broadband-penetra.csv", "broadband_penetration", "percent"),
    ("broadband/Monthly/monthly-broadband-penetr.csv", "broadband_penetration", "percent"),
    ("broadband/Annually/annual-mobile-data-usage.csv", "mobile_data_usage", "petabytes"),
    ("broadband/Monthly/monthly-mobile-data-usag.csv", "mobile_data_usage", "gigabytes"),
    ("FLL/Anually/annual-fll-subscribers.csv", "fixed_line_subscribers", "subscribers"),
    ("WLL/Annual/annual-wll-subscribers.csv", "wireless_local_loop_subscribers", "subscribers"),
]
for op, a, m in [("Jazz", "jazz-3g-4g-subscr", "jazz-3g-4g-subsc"), ("Ufone", "ufone-3g-4g-subsc", "ufone-3g-4g-subs"),
                 ("Zong", "zong-3g-4g-subscr", "zong-3g-4g-subsc"), ("Telenor", "telenor-3g-4g-sub", "telenor-3g-4g-su"),
                 ("SCO", "sco-3g-4g-subscri", "sco-3g-4g-subscr")]:
    FILES += [(f"NGMS/annual/annual-{a}.csv", f"3g4g_split:{op}", "subscribers"),
              (f"NGMS/monthly/monthly-{m}.csv", f"3g4g_split:{op}", "subscribers")]


def period_end(label):
    """'2018-19' -> 2019-06-30 (fiscal year end); 'Nov-26' -> 2026-11-30."""
    if re.fullmatch(r"\d{4}-\d{2}", label):
        return f"{int(label[:4]) + 1}-06-30", "annual"
    return (pd.to_datetime(label, format="%b-%y") + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d"), "monthly"


def load_metrics():
    parts = []
    for rel, metric, unit in FILES:
        df = pd.read_csv(SUBS / rel, encoding="utf-8-sig").drop_duplicates()   # one repeated Nov-26 row
        df = df.rename(columns={df.columns[0]: "period"})
        t = df.melt("period", var_name="series", value_name="value")
        t["technology"] = None
        if metric.startswith("3g4g_split:"):
            t["technology"], t["series"] = t["series"], metric.split(":")[1]
            metric = "mobile_broadband_by_generation"
        t["metric"], t["unit"], t["source_file"] = metric, unit, rel
        t[["period_end", "frequency"]] = [period_end(p) for p in t["period"]]
        parts.append(t)
    # FTTH by provider is a single-month snapshot laid out the other way round
    f = pd.read_csv(SUBS / "FTTH/operator wise/ftth-subscribers-operato.csv", encoding="utf-8-sig")
    f.columns = ["series", "value"]
    f = f.assign(period="Nov-26", period_end="2026-11-30", frequency="monthly", technology="FTTH",
                 metric="ftth_subscribers_by_provider", unit="subscribers",
                 source_file="FTTH/operator wise/ftth-subscribers-operato.csv")
    parts.append(f)
    df = pd.concat(parts, ignore_index=True)
    # Telenor is reported inside Ufone from Sep-26. A zero there means "merged", not "no customers".
    merged = (df.series == "Telenor") & (df.period_end >= "2026-09-30") & (df.value == 0)
    df["note"] = None
    df.loc[merged, "note"] = "Merged into Ufone from Sep-26"
    df.loc[merged, "value"] = None
    cols = ["metric", "frequency", "period", "period_end", "series", "technology", "value", "unit", "note", "source_file"]
    return df[cols].sort_values(["metric", "frequency", "period_end", "series"]).reset_index(drop=True)


def load_annual_report():
    df = pd.read_csv(OUT / "annual_report_tables.csv", dtype={"page": str, "annex": str})
    ids = ["source", "page", "annex", "metric", "unit", "entity"]
    df = df.melt(ids, var_name="fiscal_year", value_name="value").dropna(subset=["value"])
    df["period_end"] = [period_end(y)[0] for y in df.fiscal_year]
    return df


def load_bundles():
    """Mobile bundles (hybrid + data-only) as published by PTA on 30 Sep 2026."""
    rows = []
    for z in sorted(TARIFFS.rglob("*.zip")):
        kind = "hybrid" if "Hybrid" in z.name else "data_only" if "Cellular-Broadband" in z.name else None
        if not kind:
            continue
        with zipfile.ZipFile(z) as zf:
            wb = openpyxl.load_workbook(io.BytesIO(zf.read(zf.namelist()[0])), data_only=True)
        for ws in wb:
            company = None
            for n, r in enumerate(ws.iter_rows(min_row=7, values_only=True), 7):
                if r[0]:
                    company = re.sub(r"[^A-Za-z]", "", str(r[0])).title() if len(str(r[0])) < 15 else None
                if not company or not r[1]:
                    continue
                price, remark = (r[7], r[8]) if kind == "hybrid" else (r[5], r[6])
                rows.append(dict(
                    snapshot_date="2026-09-30", operator=company, bundle_type=kind, sheet=ws.title,
                    package=" ".join(str(r[1]).split()), validity=" ".join(str(r[2] or "").split()),
                    data_text=" ".join(str(r[3] or "").split()),
                    price_pkr=pd.to_numeric(price, errors="coerce"), price_text=str(price or ""),
                    price_basis="load price" if remark and "load" in str(remark).lower() else "not stated",
                    source_file=z.name, source_row=n))
    return pd.DataFrame(rows)


def main():
    DB.parent.mkdir(exist_ok=True)
    tables = {"market_metrics": load_metrics(), "annual_report": load_annual_report(), "mobile_bundles": load_bundles()}
    DB.unlink(missing_ok=True)
    con = sqlite3.connect(DB)
    for name, df in tables.items():
        df.to_sql(name, con, index=False)
        df.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig")
        print(f"{name:16s} {len(df):5d} rows")
    con.close()
    print("Saved", DB)


if __name__ == "__main__":
    main()
