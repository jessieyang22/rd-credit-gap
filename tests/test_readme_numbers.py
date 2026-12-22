"""Fails if any number in the README Results section is not in results/headline.json."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED = {"1", "9", "5", "6", "10", "65", "2022", "2023", "6765"}  # labels, years, form number, stated rates


def _values(obj):
    if isinstance(obj, dict):
        for v in obj.values():
            yield from _values(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _values(v)
    else:
        yield obj


def _fmt(v):
    out = set()
    if isinstance(v, bool):
        return out
    if isinstance(v, (int, float)):
        f = float(v)
        out |= {f"{f:,.1f}", f"{f:.1f}", f"{int(round(f)):,}", str(int(round(f)))}
        if f == int(f):
            out.add(str(int(f)))
    elif isinstance(v, str):
        out.add(v)
    return out


def _results_section():
    text = (ROOT / "README.md").read_text()
    start = text.index("## Results")
    end = text.index("## How it could plug in")
    return text[start:end]


def test_every_results_number_matches_json():
    h = json.loads((ROOT / "results" / "headline.json").read_text())
    allowed = set(ALLOWED)
    for v in _values(h):
        allowed |= _fmt(v)
    section = _results_section()
    section = re.sub(r"`[^`]*`", "", section)  # file names
    nums = re.findall(r"(?<![\w.])\d[\d,]*(?:\.\d+)?", section)
    bad = [n for n in nums if n.rstrip(",") not in allowed]
    assert not bad, f"README numbers not in headline.json: {bad}"


def test_key_phrases():
    h = json.loads((ROOT / "results" / "headline.json").read_text())
    s = _results_section()
    must = [
        f"Only {h['filed_pct']}% of R&D-active microbusinesses filed Form 6765",
        f"about {h['nonfilers']:,} of {h['rd_active_micro_firms']:,}",
        f"About {h['new_firms_not_filing_pct']}% of the net new",
        f"filed at {h['software_publishers_filed_pct']}%",
        f"filed at only {h['computer_systems_design_filed_pct']}%",
        f"${h['unclaimed_low_musd']:,}M",
        f"${h['unclaimed_mid_musd']:,}M",
        f"{h['computer_systems_design_share_of_nonfilers_pct']}% of all non-filers",
    ]
    for m in must:
        assert m in s, m
