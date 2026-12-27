"""
TelcoMetrics dashboard.
Run from the TelcoMetrics folder:   python -m streamlit run applications/app.py

Every number comes from database/telcometrics.db (built by script/build_database.py).
The file has three parts: 1) load the data  2) chart helpers  3) one section per tab.
"""
import sqlite3
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "database" / "telcometrics.db"
PAIR = "Ufone + Telenor"
BIG3 = ["Jazz", PAIR, "Zong"]
COLOURS = {"Jazz": "#257de0", PAIR: "#d9622b", "Zong": "#12907a", "Ufone": "#d9622b", "Telenor": "#7a5bd0", "SCO": "#8a8a8a"}
MEASURES = {   # label: (metric name in the database, divide by, unit)
    "Subscribers": ("mobile_subscribers", 1e6, "million"),
    "Mobile internet users": ("mobile_broadband_subscribers", 1e6, "million"),
    "Data traffic": ("mobile_data_usage", 1, "petabytes"),
    "Mobile revenue": ("mobile_revenue", 1e3, "Rs billion"),
}
INK, MUTED, GRID = "#1b2733", "#5d6b7a", "#e8ecf1"

st.set_page_config(page_title="TelcoMetrics - Pakistan mobile market", page_icon=":material/cell_tower:", layout="wide")
if not DB.exists():
    st.error("Database not found. Run  python script/build_database.py  first.")
    st.stop()


# =================================================================== 1. DATA
@st.cache_data
def query(sql, params=()):
    with sqlite3.connect(DB) as con:
        return pd.read_sql(sql, con, params=params)


def load(measure, frequency="annual", combined=True):
    """Rows = dates, columns = operators, in the display unit for this measure."""
    name, divisor, _ = MEASURES[measure]
    if name == "mobile_revenue":
        df = query("SELECT period_end, entity AS operator, value FROM annual_report WHERE metric=? AND entity<>'Total'", (name,))
    else:
        df = query("SELECT period_end, series AS operator, value FROM market_metrics WHERE metric=? AND frequency=? AND series<>'Total'",
                   (name, frequency))
        if name == "mobile_data_usage" and frequency == "monthly":
            divisor = 1e6                                  # monthly files are in GB; show petabytes
    df["period_end"] = pd.to_datetime(df.period_end)
    wide = df.pivot(index="period_end", columns="operator", values="value") / divisor
    if combined:
        wide[PAIR] = wide["Ufone"] + wide["Telenor"].fillna(0)
        return wide[BIG3 + ["SCO"]]
    return wide[["Jazz", "Zong", "Ufone", "Telenor", "SCO"]]


def share(wide):
    return wide.div(wide.sum(axis=1), axis=0) * 100


def fiscal_year(d):
    return f"{d.year - 1}-{d.year % 100:02d}"


def by_year(measure):
    wide = load(measure)
    wide.index = [fiscal_year(d) for d in wide.index]
    return wide


def revenue_per_sim():
    """Published by PTA per operator. For the pair: total revenue / total SIMs implied by the published figures."""
    df = query("SELECT metric, entity, fiscal_year, value FROM annual_report WHERE metric IN ('mobile_arpu','mobile_revenue')")
    arpu, rev = (df[df.metric == m].pivot(index="fiscal_year", columns="entity", values="value") for m in ("mobile_arpu", "mobile_revenue"))
    sims = rev / arpu
    arpu[PAIR] = (rev.Ufone + rev.Telenor) / (sims.Ufone + sims.Telenor)
    return arpu[BIG3]


def gb_per_user():
    """Average GB per mobile internet user per month, using the average of opening and closing users."""
    users = by_year("Mobile internet users")
    return (by_year("Data traffic") / ((users + users.shift()) / 2) / 12)[BIG3]


REVENUE_YEARS = list(by_year("Mobile revenue").index)      # revenue starts in 2021-22


# =================================================================== 2. LOOK AND CHART HELPERS
st.html("""<style>
.stApp {background: #f3f6f9;}
[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 4.2rem; max-width: 1250px;}
[class*="st-key-card"] {background: #fff;}
.hero {background: #10263f; color: #fff; border-radius: 14px; padding: 26px 32px; margin-bottom: 6px;}
.hero h1 {color: #fff; font-size: 2.1rem; margin: 0 0 8px; padding: 0; line-height: 1.2;}
.hero p {color: #d3dfec; font-size: 1.05rem; margin: 0; max-width: 820px;}
.hero b {color: #fff;}
[data-testid="stMetric"] {background: #fff;}
.fact {background: #fff; border: 1px solid #dde3ea; border-left: 5px solid var(--c); border-radius: 8px; padding: 12px 16px; margin-bottom: 10px;}
.fact strong {display: block; margin-bottom: 2px;}
.fact span {color: #46535f; font-size: .93rem;}
</style>""")


def style(fig, height=430, suffix=""):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), plot_bgcolor="white", paper_bgcolor="white",
                      font=dict(color=INK, size=13), legend=dict(orientation="h", y=1.12, x=0, title=None), hovermode="x unified")
    fig.update_xaxes(showgrid=False, linecolor="#cfd6de")
    fig.update_yaxes(gridcolor=GRID, ticksuffix=suffix, zeroline=False)
    return fig


def show(fig, key):
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})


def lines(wide, labels, suffix):
    fig = go.Figure()
    for op in wide.columns:
        fig.add_scatter(x=labels, y=wide[op], name=op, mode="lines+markers", line=dict(color=COLOURS[op], width=3), marker=dict(size=8),
                        hovertemplate=f"%{{y:,.1f}}{suffix}")
    style(fig, 440, "%" if suffix == "%" else "").update_xaxes(type="category")
    return fig


def fact(operator, title, text):
    st.html(f'<div class="fact" style="--c:{COLOURS[operator]}"><strong>{title}</strong><span>{text}</span></div>')


# =================================================================== 3. PAGE
monthly, rev = load("Subscribers", "monthly"), load("Mobile revenue")
lead = (rev["Jazz"].iloc[-1] / rev[PAIR].iloc[-1] - 1) * 100
st.html(f"""<div class="hero"><h1>Who is winning Pakistan's mobile market?</h1>
<p><b>Jazz.</b> The Telenor-Ufone merger created a rival almost as big in subscribers, but Jazz still earns about
<b>{lead:.0f}% more</b> mobile revenue.</p></div>""")

overview, trends, versus, whatif, prices_tab, packages, about = st.tabs([
    ":material/dashboard: Overview", ":material/show_chart: Trends", ":material/compare_arrows: Head to head", ":material/tune: What if?",
    ":material/payments: Prices", ":material/sim_card: Packages", ":material/info: Method"])

# ------------------------------------------------------------------- Overview
with overview:
    m_share, r_share = share(monthly), share(rev)
    cards = [("Jazz subscribers", f"{monthly['Jazz'].iloc[-1]:.1f}M", m_share["Jazz"].iloc[-1], monthly["Jazz"]),
             (f"{PAIR} subscribers", f"{monthly[PAIR].iloc[-1]:.1f}M", m_share[PAIR].iloc[-1], monthly[PAIR]),
             ("Jazz mobile revenue", f"Rs {rev['Jazz'].iloc[-1]:.0f}bn", r_share["Jazz"].iloc[-1], rev["Jazz"]),
             (f"{PAIR} mobile revenue", f"Rs {rev[PAIR].iloc[-1]:.0f}bn", r_share[PAIR].iloc[-1], rev[PAIR])]
    for col, (label, value, pct, trend) in zip(st.columns(4), cards):
        col.metric(label, value, f"{pct:.1f}% share", delta_color="off", delta_arrow="off", border=True,
                   chart_data=trend.round(1).tolist(), chart_type="line")
    st.caption(f"Subscribers: last 12 months to {monthly.index[-1]:%B %Y}. Revenue: financial years 2021-22 to 2025-26, latest provisional.")

    left, right = st.columns([1.75, 1])
    with left.container(border=True, key="card1"):
        st.subheader("Share of each market")
        year = st.select_slider("Slide to change the year", REVENUE_YEARS, value=REVENUE_YEARS[-1], key="score_year")
        score = pd.DataFrame({m: share(by_year(m)).loc[year] for m in MEASURES})
        fig = go.Figure()
        for op in BIG3:
            fig.add_bar(x=list(score.columns), y=score.loc[op], name=op, marker=dict(color=COLOURS[op], cornerradius=4),
                        text=[f"{v:.0f}%" for v in score.loc[op]], textposition="outside", cliponaxis=False, hovertemplate="%{y:.1f}%")
        fig.update_layout(barmode="group", bargap=.25, bargroupgap=.06)
        style(fig, 360).update_yaxes(range=[0, 50], visible=False)
        show(fig, "score")
        st.caption("SCO, which has about 1%, is not shown.")
    with right:
        st.subheader("What the data says")
        sub, use = share(by_year("Subscribers")), share(by_year("Data traffic"))
        fact("Jazz", "Jazz turns size into money", f"{sub['Jazz'].iloc[-1]:.0f}% of subscribers, but {r_share['Jazz'].iloc[-1]:.0f}% of revenue.")
        fact(PAIR, "The merged company is big, not rich", f"{sub[PAIR].iloc[-1]:.0f}% of subscribers, but {r_share[PAIR].iloc[-1]:.0f}% of revenue.")
        fact("Zong", "Zong lost its lead in data", f"From {use['Zong'].iloc[0]:.0f}% of all mobile data in 2018-19 to {use['Zong'].iloc[-1]:.0f}% in 2025-26.")
        gain = monthly.loc["2026-11-30"] - monthly.loc["2026-08-31"]
        fact("Jazz", "Since the merger, Jazz has added most", f"+{gain['Jazz']:.1f}M subscribers in three months, against +{gain[PAIR]:.1f}M for the merged company. An early sign only.")

# ------------------------------------------------------------------- Trends
with trends:
    with st.container(border=True, key="card2"):
        a, b, c = st.columns([2.2, 1.2, 1])
        measure = a.segmented_control("Measure", list(MEASURES), default="Subscribers", required=True, key="t_measure")
        view = b.segmented_control("Show", ["Market share", "Actual numbers"], default="Market share", required=True, key="t_view")
        yearly_only = measure == "Mobile revenue"
        freq = c.segmented_control("Period", ["Yearly", "Monthly"], default="Yearly", required=True, disabled=yearly_only, key="t_freq")
        d, e = st.columns([2.2, 2.2])
        combined = d.toggle("Add Ufone and Telenor together", value=True, key="t_combined",
                            help="Keeps the comparison fair before and after the merger.")
        frequency = "monthly" if freq == "Monthly" and not yearly_only else "annual"
        wide = load(measure, frequency, combined)
        unit = MEASURES[measure][2]
        shown = share(wide) if view == "Market share" else wide
        labels = [f"{x:%b %Y}" if frequency == "monthly" else fiscal_year(x) for x in wide.index]
        picked = e.pills("Operators", list(shown.columns), default=[o for o in shown.columns if o != "SCO"], selection_mode="multi",
                         key=f"t_ops_{combined}", label_visibility="collapsed")
        if picked:
            fig = lines(shown[picked], labels, "%" if view == "Market share" else f" {unit}")
            if frequency == "monthly" and "Sep 2026" in labels:
                fig.add_vline(x=labels.index("Sep 2026") - .5, line_dash="dot", line_color=MUTED)
                fig.add_annotation(x=labels.index("Sep 2026") - .5, y=1.02, yref="paper", text="Merger appears in the data", showarrow=False,
                                   xanchor="right", xshift=-6, font=dict(color=MUTED, size=12))
            show(fig, "trend")
        else:
            st.info("Choose at least one operator.")
        if frequency == "monthly" and not combined:
            st.info("Ufone's jump in September is the merger, not new customers. PTA reports Telenor inside Ufone from that month.")
        st.caption(f"{measure}, " + ("share of market." if view == "Market share" else f"{unit}.") + (" 2025-26 is provisional." if yearly_only else ""))
        table = shown.copy(); table.index = labels; table.index.name = "Period"
        with st.expander("See and download the numbers"):
            st.dataframe(table.round(2), width="stretch")
            st.download_button("Download as CSV", table.round(4).to_csv().encode("utf-8-sig"), "telcometrics_trends.csv", "text/csv")

# ------------------------------------------------------------------- Head to head
with versus:
    with st.container(border=True, key="card3"):
        a, b, c = st.columns(3)
        one = a.selectbox("First company", BIG3, index=0, key="v_one")
        two = b.selectbox("Second company", [o for o in BIG3 if o != one], key="v_two")
        year = c.selectbox("Year", REVENUE_YEARS[::-1], key="v_year")
        tests = [("Subscribers", by_year("Subscribers"), "{:.1f}M"), ("Mobile internet users", by_year("Mobile internet users"), "{:.1f}M"),
                 ("Data traffic", by_year("Data traffic"), "{:,.0f} PB"), ("Mobile revenue", by_year("Mobile revenue"), "Rs {:.0f}bn"),
                 ("Revenue per SIM, per month", revenue_per_sim(), "Rs {:.0f}"), ("Data per user, per month", gb_per_user(), "{:.1f} GB")][::-1]
        names = [t[0] for t in tests]
        v1, v2 = ([t[1].loc[year, o] for t in tests] for o in (one, two))
        fig = go.Figure()
        for op, vals, other in [(one, v1, v2), (two, v2, v1)]:
            fig.add_bar(y=names, x=[p / (p + q) * 100 for p, q in zip(vals, other)], orientation="h", name=op, marker_color=COLOURS[op],
                        text=[t[2].format(v) for t, v in zip(tests, vals)], textposition="inside", insidetextanchor="middle",
                        textfont=dict(color="white", size=14), hoverinfo="skip")
        fig.update_layout(barmode="stack", bargap=.3, legend_traceorder="normal")
        style(fig, 430).update_xaxes(visible=False)
        fig.update_yaxes(showgrid=False, tickfont_size=13)
        fig.add_vline(x=50, line_color="white", line_width=2, line_dash="dot")
        wins = sum(p > q for p, q in zip(v1, v2))
        st.subheader(f"{one} leads on {wins} of {len(tests)} measures against {two}")
        show(fig, "versus")
        st.caption("Each bar is split between the two companies; past the dotted line means ahead. Revenue per SIM is published by PTA; "
                   "the Ufone + Telenor figure and data per user are calculated from PTA data.")

# ------------------------------------------------------------------- What if
with whatif:
    with st.container(border=True, key="card4"):
        st.subheader("What would it take for Ufone + Telenor to catch Jazz?")
        st.markdown("Move the sliders to change the merged company. Jazz stays at its 2025-26 level.")
        a, b = st.columns(2)
        per_sim = a.slider("Extra revenue from each SIM", 0, 50, 0, format="+%d%%", key="w_sim")
        more = b.slider("Extra subscribers", 0, 30, 0, format="+%d%%", key="w_subs")
        now, jazz = rev[PAIR].iloc[-1], rev["Jazz"].iloc[-1]
        new = now * (1 + per_sim / 100) * (1 + more / 100)
        fig = go.Figure()
        fig.add_bar(y=["Jazz", PAIR], x=[jazz, now], orientation="h", marker_color=[COLOURS["Jazz"], COLOURS[PAIR]], name="2025-26 actual",
                    text=[f"Rs {jazz:.0f}bn", f"Rs {now:.0f}bn"], textposition="inside", textfont=dict(color="white", size=15), hoverinfo="skip")
        fig.add_bar(y=[PAIR], x=[new - now], orientation="h", marker=dict(color="#f0b79c"), name="Added by your sliders",
                    text=[f"+{new - now:.0f}bn" if new - now > 12 else ""], textposition="inside", textfont=dict(color=INK, size=14), hoverinfo="skip")
        fig.add_vline(x=jazz, line_dash="dot", line_color=COLOURS["Jazz"])
        fig.update_layout(barmode="stack", showlegend=False, bargap=.35)
        style(fig, 250).update_xaxes(range=[0, 560], visible=False)
        fig.update_yaxes(autorange="reversed", showgrid=False, tickfont_size=13)
        show(fig, "whatif")
        if new >= jazz:
            st.success(f"**Ahead of Jazz** by Rs {new - jazz:.0f} billion a year.")
        else:
            st.info(f"**Still behind Jazz** by Rs {jazz - new:.0f} billion a year. With no new subscribers, it needs about "
                    f"{(jazz / now - 1) * 100:.0f}% more from each SIM.")
        st.caption("This is simple arithmetic, not a forecast. In reality Jazz would respond, and raising prices could lose customers.")

# ------------------------------------------------------------------- Prices
with prices_tab:
    with st.container(border=True, key="card5"):
        st.subheader("Are mobile services really getting more expensive?")
        adjust = st.toggle("Remove inflation", value=True, key="p_real")
        ar = query("SELECT metric, entity, fiscal_year, value FROM annual_report")
        pick = lambda m, e: ar[(ar.metric == m) & (ar.entity == e)].set_index("fiscal_year").value.sort_index()
        years = REVENUE_YEARS[1:]
        inflation = pick("cpi_avg_inflation", "National")[years].copy(); inflation.iloc[0] = 0      # 2022-23 is the starting point
        level = (1 + inflation / 100).cumprod()
        for col, (m, e, title) in zip(st.columns(2), [("revenue_per_gb", "Mobile broadband", "Operator revenue per GB"),
                                                     ("mobile_arpu", "Total", "Operator revenue per SIM per month")]):
            s = pick(m, e)[years]; nominal = s / s.iloc[0] * 100; real = nominal / level
            fig = go.Figure()
            fig.add_scatter(x=years, y=nominal, name="As published", mode="lines+markers", hovertemplate="%{y:.1f}",
                            line=dict(color="#257de0", width=3), marker=dict(size=8))
            if adjust:
                fig.add_scatter(x=years, y=real, name="After inflation", mode="lines+markers", hovertemplate="%{y:.1f}",
                                line=dict(color="#d9622b", width=3), marker=dict(size=8))
            fig.add_hline(y=100, line_color="#9aa5b1", line_width=1)
            style(fig, 360).update_yaxes(range=[75, 160]); fig.update_xaxes(type="category"); fig.update_layout(showlegend=True)
            with col:
                st.markdown(f"**{title}:** Rs {s.iloc[0]:g} to Rs {s.iloc[-1]:g}")
                show(fig, m)
                st.caption(f"Published {nominal.iloc[-1] - 100:+.0f}%" + (f", after inflation {real.iloc[-1] - 100:+.0f}%." if adjust else "."))
        st.caption("Index, 2022-23 = 100. Inflation: Pakistan Bureau of Statistics, average national CPI.")

# ------------------------------------------------------------------- Packages
with packages:
    with st.container(border=True, key="card6"):
        st.subheader("What can you get for your budget?")
        b = query("SELECT operator, bundle_type, sheet, package, validity, data_text, price_pkr FROM mobile_bundles")
        c1, c2 = st.columns([1.2, 1])
        op = c1.segmented_control("Operator", sorted(b.operator.unique()), default="Jazz", required=True, key="k_op")
        length = c2.segmented_control("Length", ["Daily", "Weekly", "Monthly", "All"], default="Monthly", required=True, key="k_len")
        c3, c4 = st.columns([1.2, 1])
        budget = c3.slider("Maximum price (Rs)", 50, 4000, 4000, step=50, key="k_budget")
        search = c4.text_input("Search by name or app", placeholder="For example: WhatsApp", key="k_search")
        f = b[(b.operator == op) & (b.price_pkr <= budget)]
        if length != "All":
            f = f[f.sheet.str.strip() == length]
        if search:
            words = {"whatsapp": r"(?i:whatsapp)|\bWA\b", "youtube": r"(?i:youtube)|\bYT\b", "facebook": r"(?i:facebook)|\bFB\b"}.get(search.strip().lower())
            text = f.package + " " + f.data_text
            f = f[text.str.contains(words, regex=True) if words else text.str.contains(search.strip(), case=False, regex=False)]
        st.markdown(f"**{len(f)} packages found**")
        st.dataframe(f.sort_values("price_pkr")[["package", "validity", "data_text", "price_pkr"]], hide_index=True, width="stretch", column_config={
            "package": "Package", "validity": "Valid for", "data_text": "Data",
            "price_pkr": st.column_config.ProgressColumn("Price (Rs)", min_value=0, max_value=4000, format="%.0f")})
        st.warning("Prices are not comparable between operators. Jazz and Telenor prices include sales tax only; Zong and Ufone prices include all taxes.")
        st.caption("PTA tariff files, 30 September 2026. Prices may have changed since.")

# ------------------------------------------------------------------- Method
with about:
    with st.container(border=True, key="card7"):
        st.subheader("Data and method")
        st.markdown("""
- **Sources:** PTA subscriber files, PTA Annual Report 2025-26, PTA tariff files (30 September 2026) and Pakistan Bureau of Statistics inflation.
- **Ufone + Telenor:** added together in every year, so the merger does not look like sudden growth.
- **A subscriber is a SIM, not a person.** Many people use more than one.
- **Financial years** run from July to June.
- **What this cannot show:** why things changed. It does not prove that the merger caused any gain or loss, and there are only three months of data since it appeared.
""")
        log = ROOT / "documentation" / "data_quality_log.md"
        if log.exists():
            with st.expander("Data quality log: problems found and how each was handled"):
                st.markdown(log.read_text(encoding="utf-8").replace("# TelcoMetrics - Data Quality Log", "").replace("\n## ", "\n#### "))
        st.download_button("Download the full database (SQLite)", DB.read_bytes(), "telcometrics.db")
