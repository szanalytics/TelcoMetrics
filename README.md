# TelcoMetrics: who is winning Pakistan's mobile market?

An interactive dashboard on Pakistan's mobile operators before and after the Telenor-Ufone merger, built from public data.

**Live dashboard:** https://szanalytics-telcometrics.streamlit.app

![Dashboard overview](reports/dashboard.png)

## The answer: Jazz

| 2025-26 | Jazz | Ufone + Telenor | Zong |
|---|---|---|---|
| Share of subscribers (June 2026) | 36.3% | 36.0% | 26.7% |
| Share of mobile data traffic | 35.8% | 28.3% | 35.2% |
| Share of mobile revenue | 42.1% | 32.3% | 24.7% |

- **The merger created a near-tie in subscribers, but not in money.** Jazz earns about 30% more mobile revenue.
- **Zong lost its lead in data.** It carried 52% of mobile data in 2018-19 and 35% in 2025-26.
- **Most revenue growth was inflation.** From 2021-22 to 2025-26, revenue after inflation changed by -2.7% at Jazz,
  -4.1% at Ufone + Telenor and +4.8% at Zong.

Full write-up: [reports/findings.md](reports/findings.md)

## What it does

1. Cleans 28 CSV files and PTA tariff workbooks, and combines them with tables from PTA's annual report.
2. Stores everything in one SQLite database.
3. Presents it in a Streamlit dashboard with trends, head-to-head comparisons, a "what if" calculator and a package finder.

## Data problems found and handled

- Two files that looked like duplicates were a different dataset, covering AJK and Gilgit-Baltistan.
- Telenor falls to zero in September 2026 because it is reported inside Ufone. It is stored as missing, not zero.
- PTA revised its revenue figures between reports, so the old and new series are never joined.
- Operators' package prices include different taxes, so they are not compared with each other.

See the [data quality log](documentation/data_quality_log.md).

## Run it yourself

```
python -m pip install -r requirements.txt
python script/build_database.py
python -m streamlit run applications/app.py
```

## Limits

A subscriber is a SIM, not a person. Revenue for 2025-26 is provisional. The data shows what changed, not why, and covers
only three months since the merger appeared in the figures.

## Tools

Python, pandas, SQL (SQLite), Plotly, Streamlit, matplotlib. Built with AI assistance (Claude) for coding and analysis.

## Sources

[Pakistan Telecommunication Authority](https://www.pta.gov.pk/) and [Pakistan Bureau of Statistics](https://www.pbs.gov.pk/).
This is an independent project and is not connected to PTA or any operator.
