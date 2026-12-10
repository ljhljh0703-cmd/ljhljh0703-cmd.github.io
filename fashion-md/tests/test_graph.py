# 시즌 계산 함수 시험
import pytest
from graph import season_of, season_months, season_label, prev_season, ly


@pytest.mark.parametrize("ym,sid", [("2019-12", "WI20"), ("2020-01", "WI20"), ("2020-02", "WI20"), ("2020-03", "SP20"),
                                    ("2020-05", "SP20"), ("2020-06", "SU20"), ("2020-08", "SU20"), ("2019-09", "AU19"), ("2019-11", "AU19")])
def test_season_of(ym, sid):
    assert season_of(ym) == sid


def test_season_months_winter_crosses_year():
    assert season_months("WI20") == ["2019-12", "2020-01", "2020-02"]


@pytest.mark.parametrize("sid,ms", [("SP20", ["2020-03", "2020-04", "2020-05"]), ("SU19", ["2019-06", "2019-07", "2019-08"]),
                                    ("AU18", ["2018-09", "2018-10", "2018-11"])])
def test_season_months(sid, ms):
    assert season_months(sid) == ms


def test_season_label():
    assert season_label("WI20") == "2019-20 겨울"
    assert season_label("SU20") == "2020 여름"


@pytest.mark.parametrize("sid,prev", [("WI20", "AU19"), ("SP20", "WI20"), ("SU20", "SP20"), ("AU19", "SU19")])
def test_prev_season(sid, prev):
    assert prev_season(sid) == prev


def test_ly():
    assert ly("SU20") == "SU19"
    assert ly("WI20") == "WI19"


def test_months_and_season_round_trip():
    for sid in ["WI19", "SP19", "SU19", "AU19", "WI20", "SP20", "SU20"]:
        assert all(season_of(m) == sid for m in season_months(sid))
