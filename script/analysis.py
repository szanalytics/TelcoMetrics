"""
TelcoMetrics - Stage 2: who is really winning after the Telenor-Ufone merger?
Run after build_database.py:   python script/analysis.py

Ufone and Telenor are added together in EVERY year, so the comparison is fair
before and after the merger. Charts 03-06 are saved in 'reports'.
"""
import sqlite3
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
con = sqlite3.connect(ROOT / "database" / "telcometrics.db")
PAIR = "Ufone + Telenor"
COLOURS = {"Jazz": "#257de0", PAIR: "#d9622b", "Zong": "#12907a"}
INK, MUTED, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.edgecolor": GRID,
                     "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "ytick.left": False})


def combine(df):
    """One column per company, one row per period, with Ufone and Telenor added together."""
    w = df.pivot(index="period_end", columns="name", values="value").fillna(0)
    w[PAIR] = w["Ufone"] + w["Telenor"]
    return w[["Jazz", PAIR, "Zong", "SCO"]]


def metric(name, frequency="annual"):
    return combine(pd.read_sql("SELECT period_end, series AS name, value FROM market_metrics WHERE metric=? AND frequency=?",
                               con, params=(name, frequency)))


def share(df):
    return df.div(df.sum(axis=1), axis=0) * 100


def frame(title, subtitle, source, size=(9, 5), **adjust):
    fig, ax = plt.subplots(figsize=size, dpi=160)
    fig.text(.05, .945, title, fontsize=12.5, weight="bold")
    fig.text(.05, .9, subtitle, color=MUTED, fontsize=9)
    fig.text(.05, .02, source, color=MUTED, fontsize=8)
    fig.subplots_adjust(**{**dict(left=.07, right=.97, top=.84, bottom=.12), **adjust})
    return fig, ax


def save(fig, name):
    fig.savefig(ROOT / "reports" / name)
    plt.close(fig)


# ---------------------------------------------------------------- the numbers
subs, bb, usage = metric("mobile_subscribers"), metric("mobile_broadband_subscribers"), metric("mobile_data_usage")
rev = combine(pd.read_sql("SELECT period_end, entity AS name, value FROM annual_report WHERE metric='mobile_revenue' AND entity<>'Total'", con))
infl = pd.read_sql("SELECT value FROM annual_report WHERE metric='cpi_avg_inflation' ORDER BY period_end", con).value
prices = (1 + infl / 100).prod()                       # price level 2025-26 relative to 2021-22

score = pd.DataFrame({"Subscribers": share(subs).iloc[-1], "Mobile internet users": share(bb).iloc[-1],
                      "Data traffic": share(usage).iloc[-1], "Mobile revenue": share(rev).iloc[-1]}).T
print("A. Share of each market, 2025-26 (%)\n", score.round(1), "\n")

growth = pd.DataFrame({"published": rev.iloc[-1] / rev.iloc[0] - 1, "after inflation": rev.iloc[-1] / rev.iloc[0] / prices - 1}) * 100
print("B. Mobile revenue growth, 2021-22 to 2025-26 (%)\n", growth.round(1), "\n")

print("C. Subscribers added June 2019 to June 2026 (millions)\n", ((subs.iloc[-1] - subs.iloc[0]) / 1e6).round(2).to_string(), "\n")

monthly = metric("mobile_subscribers", "monthly")
since = (monthly.loc["2026-11-30"] - monthly.loc["2026-08-31"]) / 1e6
print("D. Subscribers added August to November 2026 (millions)\n", since.round(2).to_string(), "\n")

# Concentration (HHI): square each company's share and add them up. Before = Ufone and Telenor counted separately.
raw = pd.read_sql("SELECT period_end, series, value FROM market_metrics WHERE metric='mobile_subscribers' AND frequency='monthly' "
                  "AND series<>'Total'", con).pivot(index="period_end", columns="series", values="value").fillna(0)
hhi = (share(raw) ** 2).sum(axis=1)
print(f"E. Market concentration (HHI): Aug 2026 {hhi['2026-08-31']:.0f} -> Sep 2026 {hhi['2026-09-30']:.0f}")

# ---------------------------------------------------------------- 03 scorecard
fig, ax = frame("Jazz leads on every measure, and by most on money", "Share of each market, 2025-26. Subscribers and users are as of June 2026.",
                "Source: PTA subscriber and data-usage files; PTA Annual Report 2025-26, p. 134 (provisional). SCO (about 1%) not shown.", left=.2)
rows = list(score.index)[::-1]
for i, r in enumerate(rows):
    for j, c in enumerate(COLOURS):
        y = i + (1 - j) * .26
        ax.barh(y, score.loc[r, c], height=.24, color=COLOURS[c], label=c if i == 0 else None)
        ax.text(score.loc[r, c] + .5, y, f"{score.loc[r, c]:.1f}%", va="center", fontsize=9)
ax.set_yticks(range(len(rows)), rows, color=INK); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.set_xlim(0, 53)
ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1.02, .3)); save(fig, "03_scorecard.png")

# ---------------------------------------------------------------- 04 data traffic
t = share(usage)
fig, ax = frame("Zong once carried half of Pakistan's mobile data. Jazz has now passed it", "Share of mobile data traffic by financial year",
                "Source: PTA annual mobile data usage. SCO (under 1%) not shown.")
x = [f"{int(p[:4]) - 1}-{p[2:4]}" for p in t.index]
for c, dy in [("Jazz", 1.3), (PAIR, 0), ("Zong", -1.3)]:
    ax.plot(x, t[c], color=COLOURS[c], lw=2, marker="o", ms=5, mec="white", mew=1)
    ax.annotate(f"{c}  {t[c].iloc[-1]:.1f}%", (7, t[c].iloc[-1] + dy), xytext=(9, 0), textcoords="offset points", va="center")
for c, off in [("Zong", 9), ("Jazz", 9), (PAIR, -15)]:
    ax.annotate(f"{t[c].iloc[0]:.1f}%", (0, t[c].iloc[0]), xytext=(0, off), textcoords="offset points", ha="center", color=MUTED)
ax.set_ylim(0, 60); ax.set_xlim(-.4, 9.3); ax.grid(axis="y", color=GRID); ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
save(fig, "04_data_traffic.png")

# ---------------------------------------------------------------- 05 revenue after inflation
fig, ax = frame("Only Zong's revenue beat inflation among the big three", "Change in mobile revenue, 2021-22 to 2025-26, after removing inflation",
                "Source: PTA Annual Report 2025-26, p. 134 (2025-26 provisional); Pakistan Bureau of Statistics average CPI.", size=(9, 4), left=.05)
for i, c in enumerate(["Zong", "Jazz", PAIR][::-1]):
    v = growth.loc[c, "after inflation"]
    ax.barh(i, v, height=.5, color=COLOURS[c])
    ax.text(v + (.15 if v > 0 else -.15), i, f"{v:+.1f}%", va="center", ha="left" if v > 0 else "right", weight="bold")
    ax.text(-9.5, i, f"{c}\n", va="center"); ax.text(-9.5, i - .14, f"published: {growth.loc[c, 'published']:+.0f}%", va="center", color=MUTED, fontsize=8.5)
ax.axvline(0, color=MUTED, lw=1); ax.set_yticks([]); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.set_xlim(-10, 7)
save(fig, "05_real_revenue_growth.png")

# ---------------------------------------------------------------- 06 since the merger
fig, ax = frame("Jazz has added the most subscribers since the merger showed up in the data", "Net subscribers added, August to November 2026, in millions",
                "Source: PTA monthly subscriber data. Only three months, so treat this as an early sign, not a trend.", size=(9, 4), left=.2)
for i, c in enumerate(["Zong", PAIR, "Jazz"]):
    ax.barh(i, since[c], height=.5, color=COLOURS[c]); ax.text(since[c] + .02, i, f"+{since[c]:.2f}M", va="center", weight="bold")
ax.set_yticks(range(3), ["Zong", PAIR, "Jazz"], color=INK); ax.set_xticks([]); ax.spines["bottom"].set_visible(False); ax.set_xlim(0, 1.6)
save(fig, "06_since_merger.png")
print("\nSaved charts 03-06 in the reports folder")
