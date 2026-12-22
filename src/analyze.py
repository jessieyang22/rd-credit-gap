"""R&D credit claim gap for US microbusinesses (1 to 9 employees).

Reads NSF NCSES Annual Business Survey tables (public domain, US government)
and writes results/*.json and results/*.csv.

Sources
  nsf26321 = ABS 2024 release, data year 2023
  nsf25303 = ABS 2023 release, data year 2022
  tab001 = aggregate R&D cost components
  tab004 = domestic R&D performed, by industry
  tab020 = share of R&D-active firms that filed Form 6765, by industry
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "results"

# Leaf industries: every R&D-active firm falls in exactly one of these.
# Subtotal rows (31-33, 325, 334, 336, 51, 5417, and the "selected" totals) are left out.
LEAF_CODES = [
    "311–12", "313–16", "321", "322", "323", "324", "3254", "other 325", "326",
    "327", "331", "332", "333", "3344", "3345", "other 334", "335", "3364",
    "other 336", "337", "339", "42", "5112", "51 less 5112", "5413", "5415",
    "541713", "541714", "541715", "541720",
]
TOTAL_CODE = "31–33, 42, 51, 5413, 5415, 5417"

# Credit rate assumptions (stated, not estimated).
# 6% = federal Alternative Simplified Credit rate when a firm has no QREs in any
# of the 3 prior years (IRC 41(c)(4)(B)). 14% = ASC rate on QREs above half the
# prior 3-year average. We use 6% as the low case and 10% as a mid case.
RATE_LOW = 0.06
RATE_MID = 0.10
CONTRACT_SHARE = 0.65  # IRC 41(b)(3): 65% of contract research counts as QRE


def _flagged(v) -> bool:
    return isinstance(v, str) and v.strip().lower() == "r"


def read_tab020(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, header=None)
    rows = []
    for i in range(4, len(df)):
        name, code = df.iat[i, 0], df.iat[i, 1]
        if pd.isna(name) or pd.isna(code):
            continue
        rows.append(
            {
                "industry": str(name).strip(),
                "naics": str(code).strip(),
                "firms": float(df.iat[i, 2]),
                "firms_flag": _flagged(df.iat[i, 3]),
                "filed_pct": float(df.iat[i, 4]),
                "filed_flag": _flagged(df.iat[i, 5]),
            }
        )
    return pd.DataFrame(rows)


def read_tab004(path: Path) -> pd.DataFrame:
    df = pd.read_excel(path, header=None)
    rows = []
    for i in range(5, len(df)):
        name, code = df.iat[i, 0], df.iat[i, 1]
        if pd.isna(name) or pd.isna(code):
            continue
        rows.append(
            {
                "naics": str(code).strip(),
                "rd_firms": float(df.iat[i, 2]),
                "rd_k": float(df.iat[i, 4]),  # $ thousands, domestic R&D performed
                "rd_flag": _flagged(df.iat[i, 5]),
            }
        )
    return pd.DataFrame(rows)


def read_tab001(path: Path) -> dict:
    df = pd.read_excel(path, header=None)
    out = {}
    for i in range(4, len(df)):
        k = df.iat[i, 0]
        if pd.isna(k):
            continue
        out[str(k).strip()] = float(df.iat[i, 1])
    return out


def qre_proxy_share(t1: dict) -> dict:
    """Share of domestic R&D performed that looks like a QRE.

    QRE-like costs = wages + supplies + 65% of payments to others for R&D
    (excludes depreciation, expensed machinery, 'other', foreign costs).
    Scaled by the share of domestic R&D paid for by the company itself, since
    research funded by others (grants, contracts) is excluded from QREs.
    """
    dom = t1["Domestic R&D costs"]
    wages = t1["Domestic R&D costs for salaries, wages, and fringe benefits"]
    supplies = t1["Domestic R&D costs for materials and supplies"]
    contract = t1["Domestic R&D costs for payments to others for R&D"]
    cost_share = (wages + supplies + CONTRACT_SHARE * contract) / dom
    perf = t1["Domestic R&D performance"]
    self_paid = t1["Domestic R&D performance paid for by the company"]
    self_share = self_paid / perf
    return {
        "cost_share": cost_share,
        "self_funded_share": self_paid / perf,
        "qre_share": cost_share * self_share,
    }


def build_year(tag: str) -> dict:
    t20 = read_tab020(RAW / f"{tag}-tab020.xlsx")
    t04 = read_tab004(RAW / f"{tag}-tab004.xlsx")
    t01 = read_tab001(RAW / f"{tag}-tab001.xlsx")
    tot = t20[t20.naics == TOTAL_CODE].iloc[0]
    leaf = t20[t20.naics.isin(LEAF_CODES)].merge(t04, on="naics", how="left")
    leaf["nonfilers"] = leaf.firms * (1 - leaf.filed_pct / 100)
    q = qre_proxy_share(t01)
    leaf["nonfiler_rd_k"] = leaf.rd_k * (1 - leaf.filed_pct / 100)
    leaf["unclaimed_low_k"] = leaf.nonfiler_rd_k * q["qre_share"] * RATE_LOW
    leaf["unclaimed_mid_k"] = leaf.nonfiler_rd_k * q["qre_share"] * RATE_MID
    leaf["any_flag"] = leaf.firms_flag | leaf.filed_flag | leaf.rd_flag.fillna(False)
    tot04 = t04[t04.naics == TOTAL_CODE].iloc[0]
    return {
        "tag": tag,
        "total_firms": float(tot.firms),
        "total_filed_pct": float(tot.filed_pct),
        "total_rd_k": float(tot04.rd_k),
        "qre": q,
        "rows": t20,
        "leaf": leaf,
    }


def r1(x):
    return round(float(x), 1)


def main() -> dict:
    OUT.mkdir(exist_ok=True)
    y23 = build_year("nsf26321")
    y22 = build_year("nsf25303")
    leaf = y23["leaf"].copy()

    clean = leaf[~leaf.any_flag].copy()
    clean = clean.sort_values("unclaimed_low_k", ascending=False)

    def row(naics):
        r = y23["rows"]
        return r[r.naics == naics].iloc[0]

    sw, csd, info, sci = row("5112"), row("5415"), row("51"), row("5417")
    nonfilers_total = y23["total_firms"] * (1 - y23["total_filed_pct"] / 100)
    nonfilers_22 = y22["total_firms"] * (1 - y22["total_filed_pct"] / 100)
    csd_leaf = leaf[leaf.naics == "5415"].iloc[0]

    headline = {
        "year": 2023,
        "rd_active_micro_firms": int(round(y23["total_firms"])),
        "filed_pct": r1(y23["total_filed_pct"]),
        "nonfilers": int(round(nonfilers_total)),
        "filed_pct_2022": r1(y22["total_filed_pct"]),
        "rd_active_micro_firms_2022": int(round(y22["total_firms"])),
        "nonfilers_2022": int(round(nonfilers_22)),
        "filers": int(round(y23["total_firms"] - nonfilers_total)),
        "filers_2022": int(round(y22["total_firms"] - nonfilers_22)),
        "new_rd_firms": int(round(y23["total_firms"] - y22["total_firms"])),
        "new_filers": int(round((y23["total_firms"] - nonfilers_total) - (y22["total_firms"] - nonfilers_22))),
        "new_firms_not_filing_pct": r1(100 * (nonfilers_total - nonfilers_22) / (y23["total_firms"] - y22["total_firms"])),
        "computer_systems_design_filed_pct_2022": r1(y22["rows"][y22["rows"].naics == "5415"].iloc[0].filed_pct),
        "software_publishers_filed_pct": r1(sw.filed_pct),
        "computer_systems_design_filed_pct": r1(csd.filed_pct),
        "computer_systems_design_firms": int(round(csd.firms)),
        "computer_systems_design_nonfilers": int(round(csd_leaf.nonfilers)),
        "computer_systems_design_share_of_nonfilers_pct": r1(100 * csd_leaf.nonfilers / leaf.nonfilers.sum()),
        "information_filed_pct": r1(info.filed_pct),
        "rd_services_filed_pct": r1(sci.filed_pct),
        "qre_share_pct": r1(100 * y23["qre"]["qre_share"]),
        "nonfiler_rd_musd": r1(leaf.nonfiler_rd_k.sum() / 1000),
        "unclaimed_low_musd": r1(leaf.unclaimed_low_k.sum() / 1000),
        "unclaimed_mid_musd": r1(leaf.unclaimed_mid_k.sum() / 1000),
        "leaf_firms_sum": int(round(leaf.firms.sum())),
        "leaf_rd_sum_k": int(round(leaf.rd_k.sum())),
        "total_rd_k": int(round(y23["total_rd_k"])),
        "rate_low_pct": 100 * RATE_LOW,
        "rate_mid_pct": 100 * RATE_MID,
    }

    cols = ["industry", "naics", "firms", "filed_pct", "nonfilers", "rd_k",
            "nonfiler_rd_k", "unclaimed_low_k", "unclaimed_mid_k", "any_flag"]
    leaf.sort_values("unclaimed_low_k", ascending=False)[cols].round(1).to_csv(
        OUT / "industry_gap_2023.csv", index=False)

    y22l = y22["leaf"][["naics", "firms", "filed_pct", "any_flag"]].rename(
        columns={"firms": "firms_2022", "filed_pct": "filed_pct_2022", "any_flag": "flag_2022"})
    yoy = leaf[["industry", "naics", "firms", "filed_pct", "any_flag"]].merge(y22l, on="naics")
    yoy.round(1).to_csv(OUT / "industry_yoy.csv", index=False)

    top = [
        {"industry": r.industry, "naics": r.naics, "firms": int(round(r.firms)),
         "filed_pct": r1(r.filed_pct), "nonfilers": int(round(r.nonfilers)),
         "unclaimed_low_musd": r1(r.unclaimed_low_k / 1000)}
        for r in clean.head(5).itertuples()
    ]
    headline["top_clean_industries"] = top
    (OUT / "headline.json").write_text(json.dumps(headline, indent=2) + "\n")
    return headline


if __name__ == "__main__":
    h = main()
    print(json.dumps(h, indent=2))
