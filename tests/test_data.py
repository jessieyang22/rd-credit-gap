import warnings

import pytest

warnings.filterwarnings("ignore")
import analyze  # noqa: E402


@pytest.fixture(scope="module")
def y23():
    return analyze.build_year("nsf26321")


@pytest.fixture(scope="module")
def y22():
    return analyze.build_year("nsf25303")


@pytest.mark.parametrize("tag", ["nsf26321", "nsf25303"])
def test_leaf_firms_sum_to_total(tag):
    y = analyze.build_year(tag)
    assert abs(y["leaf"].firms.sum() - y["total_firms"]) <= 5


@pytest.mark.parametrize("tag", ["nsf26321", "nsf25303"])
def test_leaf_rd_sums_to_total(tag):
    y = analyze.build_year(tag)
    assert abs(y["leaf"].rd_k.sum() - y["total_rd_k"]) <= 5


def test_every_leaf_present(y23):
    assert sorted(y23["leaf"].naics) == sorted(analyze.LEAF_CODES)


def test_known_cells(y23):
    r = y23["rows"].set_index("naics")
    assert r.loc[analyze.TOTAL_CODE, "filed_pct"] == 18.8
    assert r.loc["5112", "filed_pct"] == 43.4
    assert r.loc["5415", "firms"] == 6529
    assert not r.loc["5415", "filed_flag"]
    assert r.loc["325", "filed_flag"]  # chemicals 33.7 is flagged r


def test_flag_parsing_keeps_headline_rows_clean(y23):
    r = y23["rows"].set_index("naics")
    for code in ["5112", "5415", "51", "5417", analyze.TOTAL_CODE]:
        assert not r.loc[code, "filed_flag"] and not r.loc[code, "firms_flag"]


def test_qre_share_bounds(y23):
    q = y23["qre"]
    assert 0.4 < q["qre_share"] < 0.8
