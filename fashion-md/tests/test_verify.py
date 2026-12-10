# 근거 대조기 시험
import pytest
from verify import parse_ref, lookup, same, says_matches, verify, to_scorable, row_mentions

EV = {1: {"rows": [{"type": "Dress", "units": 1000, "styles": 50, "share": 0.25},
                   {"type": "Coat", "units": 200, "styles": 10, "share": 0.10}]}}
TYPES = ["Dress", "Coat"]


def item(t, row, **kw):
    it = {"type": t, "units": {"basis": f"Q1:{row}:units", "factor": 1.1}, "styles": {"basis": f"Q1:{row}:styles", "factor": 1.0},
          "colour_mix": {"Black": 0.4, "기타": 0.6}, "material_mix": {"Jersey": 0.5, "기타": 0.5},
          "facts": [{"ref": f"Q1:{row}:units", "value": EV[1]["rows"][row]["units"], "says": "작년 판매"},
                    {"ref": f"Q1:{row}:styles", "value": EV[1]["rows"][row]["styles"], "says": "스타일"}], "lessons_used": []}
    it.update(kw)
    return it


def good_plan():
    return {"items": [item("Dress", 0), item("Coat", 1)]}


def test_parse_ref():
    assert parse_ref("Q3:4:r.units") == (3, 4, "r.units")
    assert parse_ref("bad") is None


def test_lookup_errors():
    assert lookup(EV, "Q9:0:units")[1] is not None
    assert lookup(EV, "Q1:5:units")[1] is not None
    assert lookup(EV, "Q1:0:nope")[1] is not None
    assert lookup(EV, "Q1:1:units")[0]["units"] == 200


@pytest.mark.parametrize("a,b,ok", [(1000, 1000, True), (1004, 1000, True), (1010, 1000, False), (0.2501, 0.25, True), (0.26, 0.25, False), ("x", "x", True)])
def test_same(a, b, ok):
    assert same(a, b) is ok


@pytest.mark.parametrize("says,value,ok", [("작년 140,504장", 140504, True), ("작년 150,000장", 140504, False), ("비중 25%", 0.25, True),
                                           ("10월 전년비 1.3배", 1.3, True), ("10월에 거의 같다", 1.001, True), ("숫자 없음", 5, True), ("2019년 판매 77장", 77, True)])
def test_says_matches(says, value, ok):
    assert says_matches(says, value) is ok


def test_row_mentions():
    assert row_mentions(EV[1]["rows"][0], "Dress")
    assert not row_mentions(EV[1]["rows"][0], "Coat")


def test_good_plan_passes():
    r = verify(good_plan(), EV, TYPES)
    assert r["통과"] and r["근거 유효율"] == 1.0
    assert r["수량"]["Dress"]["units"] == 1100


def test_missing_item():
    p = good_plan(); p["items"].pop()
    r = verify(p, EV, TYPES)
    assert not r["통과"] and "품목 누락" in r["문제"]["Coat"]


def test_wrong_row_basis():
    p = good_plan(); p["items"][1]["units"]["basis"] = "Q1:0:units"
    assert "Coat" in verify(p, EV, TYPES)["문제"]


def test_factor_out_of_range():
    p = good_plan(); p["items"][0]["units"]["factor"] = 4
    r = verify(p, EV, TYPES)
    assert "Dress" in r["문제"] and r["수량"]["Dress"]["units"] == 1000


def test_mix_must_sum_to_one():
    p = good_plan(); p["items"][0]["colour_mix"] = {"Black": 0.4, "기타": 0.5}
    assert "Dress" in verify(p, EV, TYPES)["문제"]


def test_fact_value_mismatch():
    p = good_plan(); p["items"][0]["facts"][0]["value"] = 1100
    r = verify(p, EV, TYPES)
    assert r["근거 유효"] == 3 and r["근거 전체"] == 4


def test_needs_two_facts():
    p = good_plan(); p["items"][0]["facts"] = p["items"][0]["facts"][:1]
    assert "근거 2개 미만" in verify(p, EV, TYPES)["문제"]["Dress"]


def test_unknown_lesson():
    p = good_plan(); p["items"][0]["lessons_used"] = ["L9"]
    assert "Dress" in verify(p, EV, TYPES, ["L1"])["문제"]
    p["items"][0]["lessons_used"] = ["L1"]
    assert verify(p, EV, TYPES, ["L1"])["통과"]


def test_extra_type():
    p = good_plan(); p["items"].append(item("Dress", 0, type="Hat"))
    assert "(목록 밖)" in verify(p, EV, TYPES)["문제"]


def test_to_scorable():
    p = good_plan(); r = verify(p, EV, TYPES)
    s = to_scorable(p, r)
    assert s["Coat"]["units"] == 220 and s["Dress"]["colour"]["Black"] == 0.4
