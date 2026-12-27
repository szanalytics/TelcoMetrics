"""
TelcoMetrics - first findings. Run after build_database.py:
    python script/first_findings.py
Reads only from the database; saves two charts in 'reports'.
"""
import sqlite3
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
con = sqlite3.connect(ROOT / "database" / "telcometrics.db")
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
BLUE, ORANGE, AQUA = "#257de0", "#d9622b", "#12907a"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.grid": True, "axes.grid.axis": "y", "grid.color": GRID})

# ---- 1. Market share, treating Ufone + Telenor as one company throughout
subs = pd.read_sql("""SELECT period_end, series, value FROM market_metrics
    WHERE metric='mobile_subscribers' AND (frequency='annual' OR period_end='2026-11-30')""", con, parse_dates=["period_end"])
w = subs.pivot(index="period_end", columns="series", values="value").fillna(0)
w["Ufone + Telenor"] = w.Ufone + w.Telenor
share = w[["Jazz", "Ufone + Telenor", "Zong"]].div(w.Total, axis=0) * 100
print(w[["Jazz", "Ufone + Telenor", "Zong"]].div(1e6).round(2)); print(share.round(2))

fig, ax = plt.subplots(figsize=(9, 5), dpi=160)
for name, c, dy in [("Jazz", BLUE, .55), ("Ufone + Telenor", ORANGE, -.55), ("Zong", AQUA, 0)]:
    s = share[name]
    ax.plot(s.index, s, color=c, lw=2, marker="o", ms=5, mec="white", mew=1)
    ax.annotate(f"{name}  {s.iloc[-1]:.1f}%", (s.index[-1], s.iloc[-1] + dy), xytext=(9, 0), textcoords="offset points", va="center")
    ax.annotate(f"{s.iloc[0]:.1f}%", (s.index[0], s.iloc[0]), xytext=(0, 9), textcoords="offset points", ha="center", color=MUTED)
ax.set_ylim(15, 45); ax.set_xlim(pd.Timestamp("2019-01-15"), pd.Timestamp("2028-11-01"))
t = list(share.index[:-1]); ax.set_xticks(t, [f"Jun {d.year}" for d in t]); ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
fig.text(.05, .95, "The merger created a near-tie, though the pair has lost 5 points of share since 2019", fontsize=12.5, weight="bold")
fig.text(.05, .905, "Share of mobile subscribers, June each year plus November 2026. Ufone and Telenor added together throughout.", color=MUTED, fontsize=9)
fig.text(.05, .02, "Source: PTA subscriber data. Axis starts at 15%. SCO (about 1%) not shown.", color=MUTED, fontsize=8)
fig.subplots_adjust(left=.07, right=.97, top=.86, bottom=.11)
fig.savefig(ROOT / "reports" / "01_market_share.png"); plt.close(fig)

# ---- 2. Did prices really rise? Remove inflation, base year 2022-23
ar = pd.read_sql("SELECT metric, entity, fiscal_year, value FROM annual_report", con)
get = lambda m, e: ar[(ar.metric == m) & (ar.entity == e)].set_index("fiscal_year").value.sort_index()
infl = get("cpi_avg_inflation", "National")
years = ["2022-23", "2023-24", "2024-25", "2025-26"]
cpi, level = {}, 1.0
for y in years:
    if y != years[0]:
        level *= 1 + infl[y] / 100
    cpi[y] = level
cpi = pd.Series(cpi)
fig, axes = plt.subplots(1, 2, figsize=(9, 4.8), dpi=160, sharey=True)
for ax, (m, e, title) in zip(axes, [("revenue_per_gb", "Mobile broadband", "Revenue per GB"), ("mobile_arpu", "Total", "Revenue per SIM per month")]):
    s = get(m, e)[years]; nom = s / s.iloc[0] * 100; real = nom / cpi
    print(m, "nominal", nom.round(1).to_dict(), "real", real.round(1).to_dict())
    ax.axhline(100, color=MUTED, lw=1)
    for ser, c, lab in [(nom, BLUE, "As published"), (real, ORANGE, "After inflation")]:
        ax.plot(years, ser, color=c, lw=2, marker="o", ms=5, mec="white", mew=1, label=lab)
        ax.annotate(f"{ser.iloc[-1] - 100:+.0f}%", (3, ser.iloc[-1]), xytext=(9, 0), textcoords="offset points", va="center", weight="bold")
    ax.set_title(f"{title}: Rs {s.iloc[0]:g} to Rs {s.iloc[-1]:g}", loc="left", fontsize=10.5); ax.set_xlim(-.2, 3.6)
axes[0].legend(frameon=False, loc="upper left")
fig.text(.05, .945, "Data looks dearer, but after inflation each GB earns less than in 2022-23", fontsize=12.5, weight="bold")
fig.text(.05, .895, "Index, 2022-23 = 100", color=MUTED, fontsize=9)
fig.text(.05, .02, "Source: PTA Annual Report 2025-26, p. 31 and 134; Pakistan Bureau of Statistics average CPI. 2025-26 provisional. Axis does not start at zero.", color=MUTED, fontsize=8)
fig.subplots_adjust(left=.06, right=.98, top=.8, bottom=.13, wspace=.08)
fig.savefig(ROOT / "reports" / "02_real_prices.png"); plt.close(fig)

rev = ar[ar.metric == "mobile_revenue"].pivot(index="fiscal_year", columns="entity", values="value")
print("FY26 revenue, PKR bn: Jazz", rev.Jazz.iloc[-1] / 1e3, "Ufone+Telenor", (rev.Ufone + rev.Telenor).iloc[-1] / 1e3)
