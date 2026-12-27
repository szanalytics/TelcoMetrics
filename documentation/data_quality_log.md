# TelcoMetrics - Data Quality Log

Checked 27 December 2026: 28 CSV files, two PTA annual reports, five PTA tariff workbooks.
Raw files are never edited. Every fix is made in `script/build_database.py`.

## Solved

| Issue | Finding | What the script does |
|---|---|---|
| Two cellular files ending in "(1)" look like duplicates | They are subscribers in AJK and Gilgit-Baltistan, in millions. They match Annex 14 of the 2025-26 report | Stored as a separate metric |
| Units of monthly data usage unknown | Gigabytes. January-June 2026 adds up to about 8,474 PB, about half of the 16,372 PB reported for the full year | Unit recorded as gigabytes |
| Mobile broadband totals for 2022 and 2023 differ by 50,000 and 110,000 between the CSVs and the 2025-26 report | The 2022-23 report agrees with the CSVs. The differences are only in the Jazz and SCO rows of the 2025-26 report | CSV values used |
| Telenor falls to zero in September 2026 | Telenor is reported inside Ufone from that month | Stored as blank with a note, not as zero |
| November 2026 appears twice in monthly data usage | Exact duplicate row | Duplicate removed |

## Open - use with care

| Issue | Effect |
|---|---|
| Telenor 3G + 4G for 2022-23 adds to 25,841,286, but the operator total is 25,700,317 | 140,969 difference. Do not use that year's Telenor 3G/4G split for precise claims |
| Data usage total for 2020-21 is 6,855 PB in the CSV, but operators add to 6,853, which the 2022-23 report also shows | Use 6,853 |
| Revenue and ARPU were revised between reports. Mobile revenue for 2022-23 was Rs 571.9bn, now Rs 529.1bn. Revenue per GB was Rs 32.8, now Rs 25.5 | Never join a series from the old report to one from the new report |
| Fixed 4G falls from 580,070 to 225,266 in September 2026, while fibre jumps by about 452,000 | Possibly a reporting change. Do not describe it as real growth without checking |
| Mobile broadband penetration for June 2026 is 63.29% in the monthly file and 63.39% in the annual file | Small. Use one file consistently |
| Two monthly files cover November 2025-October 2026, the others December 2025-November 2026 | The November 2026 values are missing for those two |
| WLL data stops at 2023-24 | No later values supplied |
| Jazz 3G is zero from 2024-25 | Confirm the reason before explaining it |

## Tariffs

- PTA's own footnote says Jazz and Telenor prices include the 19.5% sales tax only, while Zong and Ufone prices
  include all taxes. **Raw prices must not be compared across operators** until this is adjusted.
- Ufone has a blank "Monthly Snapchat Offer" and another with 200 GB at Rs 2,500. The second name is probably wrong.
- One Ufone bundle has no price and one is listed as free.
- The five-quarter price history from PTA's web page is not in the folder. Only 30 September 2026 is.

## Limits on forecasting

There are 8 annual points and 12 monthly points per series, and the merger falls inside the monthly period.
That supports trend lines, not serious machine learning. More monthly history would be needed.
