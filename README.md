# rd-credit-gap

How many small US companies that do R&D never file for the federal R&D tax credit, and where they are.

## Why this exists

[ClaimKit](https://claimkit.co/) (YC Fall 2026, San Francisco) is an AI-native tax firm that starts with R&D tax credits in the US, UK, and Australia ([YC page](https://www.ycombinator.com/companies/claimkit)). It connects to a company's repos, project tools, and accounts, sorts costs, and has a specialist review each claim before it produces Form 6765 and the state credit filings ([claimkit.co](https://claimkit.co/)).

The question I wanted to answer for a firm like that is simple. Among the smallest companies that actually spend on R&D, how many skip the credit entirely, and in which industries? That is the pool a low-cost, mostly automated claim process can reach that a traditional consultant usually can't.

## Data

All inputs are public tables from the NSF National Center for Science and Engineering Statistics (NCSES), Annual Business Survey, microbusiness R&D module (companies with 1 to 9 employees). NCSES tables are US government works, so they can be redistributed. Raw files are in `data/raw/`.

| File | What it is |
|---|---|
| `nsf26321-tab020.xlsx` | Share of R&D-active firms that filed Form 6765, by industry, 2023 ([NSF 26-321](https://ncses.nsf.gov/pubs/nsf26321)) |
| `nsf26321-tab004.xlsx` | Domestic R&D performed, by industry, 2023 |
| `nsf26321-tab001.xlsx` | R&D cost components (wages, supplies, contract R&D, funding source), 2023 |
| `nsf25303-*.xlsx` | Same tables for 2022 ([NSF 25-303](https://ncses.nsf.gov/pubs/nsf25303)) |

Two source quirks worth knowing.
1. The 2022 Table 20 column header says "filed Form 6765 in 2021" even though the table is for data year 2022. I kept NSF's numbers as published and treat it as the 2022 row.
2. Cells marked "r" have a relative standard error above 50%. The code parses that flag into its own column, and nothing flagged is used in the headline findings below.

## What I built

- `src/analyze.py` parses the NSF sheets (including the "r" reliability flags), keeps only leaf industries so nothing is double counted, and writes `results/headline.json`, `results/industry_gap_2023.csv`, and `results/industry_yoy.csv`.
- `src/asc.py` is a small federal Alternative Simplified Credit estimator (14% above half the prior 3-year average, 6% when any prior year has no QREs, optional 280C reduced election). It is a screening tool, not tax advice.
- `tests/` checks that leaf industries sum back to the published totals (firms and dollars), that the reliability flags parse correctly, that the credit math follows the statute's formulas, and that every headline number in this README matches `results/headline.json`.

## Results (2023, companies with 1 to 9 employees)

- **Only 18.8% of R&D-active microbusinesses filed Form 6765.** That leaves about 15,086 of 18,579 companies doing R&D without claiming the credit.
- **The gap widened.** The number of R&D-active micro firms grew from 14,353 in 2022 to 18,579 in 2023 (+4,226), but filers only grew from 3,215 to 3,493 (+278). About 93.4% of the net new R&D-active firms did not file. The filing rate went from 22.4% to 18.8%. NSF does not publish standard errors for this change, so read it as a direction, not a tested decline.
- **Same kind of work, very different claim rates.** Software publishers filed at 43.4%. Computer systems design and related services (custom software, IT services, dev shops) filed at only 11.3%, down from 17.0% in 2022. That one industry has 6,529 R&D-active micro firms and about 5,791 non-filers, which is 38.4% of all non-filers.
- **Other clean (non-flagged) rates.** Information overall 36.4%, scientific R&D services 24.0%.
- **Rough dollar size.** Non-filing firms account for about $4,682.6M of domestic R&D if they spend like filers in the same industry. About 58.3% of domestic R&D looks like qualified research expense (wages, supplies, and 65% of contract research, limited to self-funded R&D). At the 6% startup ASC rate that is about $163.9M a year of unclaimed federal credit, and about $273.2M at a 10% blended rate. These are order-of-magnitude numbers (see limits).

Top 5 industries by unclaimed credit at 6%, non-flagged rows only.

| Industry | NAICS | R&D firms | Filed % | Non-filers | Unclaimed at 6% ($M) |
|---|---|---|---|---|---|
| Computer systems design and related services | 5415 | 6,529 | 11.3 | 5,791 | 48.3 |
| R&D in physical, engineering, and life sciences | 541715 | 2,185 | 23.8 | 1,665 | 30.8 |
| R&D in biotechnology | 541714 | 1,246 | 25.4 | 930 | 23.1 |
| Architectural, engineering, and related services | 5413 | 2,373 | 13.2 | 2,060 | 18.1 |
| Software publishers | 5112 | 2,199 | 43.4 | 1,245 | 14.8 |

Full table is in `results/industry_gap_2023.csv` and the 2022 vs 2023 comparison is in `results/industry_yoy.csv`.

## How it could plug in

The cheapest new claims are probably small dev shops and IT services firms (NAICS 5415). They do software R&D that looks a lot like what software publishers claim, but they file at about a quarter of the rate. A credit calculator or outbound list aimed at that segment, using a screening estimate like `src/asc.py`, would go after the biggest pool of non-filers.

## How to run

```bash
python3.12 -m venv .venv
.venv/bin/pip install pandas openpyxl pytest
.venv/bin/python src/analyze.py
.venv/bin/python -m pytest -q
```

## Limits

- The filing share is a share of firms, not of dollars. Turning it into dollars assumes non-filers spend like filers in the same industry. Filers are probably bigger on average, so the dollar estimate likely overstates the gap.
- The QRE share is a proxy built from aggregate cost lines, not from firm records. Some non-filers may have had a good reason not to file (no qualifying activity, losses with no use for the credit and not eligible for the payroll offset, or R&D that fails the four-part test).
- Only companies with 1 to 9 employees in the industries NSF surveys are covered. State credits are not included.
- Firm counts are NSF weighted estimates, rounded. Non-filer counts are firms times the rounded published percentage.
