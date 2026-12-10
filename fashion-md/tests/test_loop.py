# 교훈 고리의 효과 판정과 대체 시험
from loop import review, apply_replaces


def tab(rows):
    return {"시즌": "SP20", "표": rows}


def row(t, e, ly, used):
    return {"품목": t, "오차%": e, "작년안 오차%": ly, "쓴 교훈": used}


def test_review_records_history():
    L = [{"id": "L1", "status": "active"}]
    review(L, tab([row("Dress", 5, 10, ["L1"]), row("Coat", 3, 1, ["L1"])]))
    assert L[0]["history"] == [{"시즌": "SP20", "쓴 품목": 2, "작년안보다 나음": 1}]
    assert L[0].get("strikes", 0) == 0


def test_review_strikes_and_retires():
    L = [{"id": "L1", "status": "active", "strikes": 1}]
    review(L, tab([row("Dress", 20, 10, ["L1"]), row("Coat", -30, 5, ["L1"])]))
    assert L[0]["status"] == "retired"


def test_review_ignores_unused_and_inactive():
    L = [{"id": "L1", "status": "active"}, {"id": "L2", "status": "retired"}]
    review(L, tab([row("Dress", 20, 10, ["L2"])]))
    assert "history" not in L[0] and "history" not in L[1]


def test_review_resets_strikes_when_better():
    L = [{"id": "L1", "status": "active", "strikes": 1}]
    review(L, tab([row("Dress", 1, 10, ["L1"])]))
    assert L[0]["strikes"] == 0 and L[0]["status"] == "active"


def test_apply_replaces():
    L = [{"id": "L1", "status": "active"}, {"id": "L2", "status": "active"}]
    new = [{"id": "L3", "replaces": ["L1", "L9"]}]
    apply_replaces(L, new)
    assert L[0]["status"] == "superseded" and L[0]["superseded_by"] == "L3"
    assert L[1]["status"] == "active"


def test_apply_replaces_skips_inactive():
    L = [{"id": "L1", "status": "retired"}]
    apply_replaces(L, [{"id": "L4", "replaces": ["L1"]}])
    assert L[0]["status"] == "retired"
