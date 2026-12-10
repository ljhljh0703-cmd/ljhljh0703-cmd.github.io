# 채점 함수 시험
import pytest
from score import mix_error, _months_before, OTHER


def test_mix_error_zero_when_equal():
    m = {"A": 0.5, "B": 0.3, "C": 0.2}
    assert mix_error(m, m, ["A", "B"]) == pytest.approx(0.0)


def test_mix_error_total_variation():
    plan = {"A": 0.6, "B": 0.4}
    act = {"A": 0.4, "B": 0.6}
    assert mix_error(plan, act, ["A", "B"]) == pytest.approx(0.2)


def test_mix_error_folds_unlisted_into_other():
    plan = {"A": 0.5, OTHER: 0.5}
    act = {"A": 0.5, "B": 0.3, "C": 0.2}
    assert mix_error(plan, act, ["A", "B"]) == pytest.approx(0.3)


def test_mix_error_renormalises_over_one():
    plan = {"A": 1.0, "B": 1.0}
    act = {"A": 0.5, "B": 0.5}
    assert mix_error(plan, act, ["A", "B"]) == pytest.approx(0.0)


def test_mix_error_range():
    assert 0 <= mix_error({"A": 1.0}, {"B": 1.0}, ["A", "B"]) <= 1


def test_months_before_crosses_year():
    assert _months_before("2020-02", 3) == ["2020-02", "2020-01", "2019-12"]


def test_months_before_one():
    assert _months_before("2019-10", 1) == ["2019-10"]
