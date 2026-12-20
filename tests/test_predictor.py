import pytest

from src.config import FEATURE_GROUPS
from src.predictor import InputError, Predictor

BASE = {"waktu": "2016-05-20T19:00", "daya_sekarang_w": 600, "daya_1jam_w": 900, "daya_3jam_w": 700,
        "daya_24jam_w": 580, "lampu_1jam_w": 30, "suhu_luar_c": 12, "rh_luar": 70, "suhu_dalam_c": 21, "rh_dalam": 40}


@pytest.fixture(scope="module")
def pred():
    return Predictor.load()


def test_output_structure(pred):
    r = pred.predict(BASE)
    for k in ["prediksi_wh", "rentang_wh", "tipikal_wh", "status", "penjelasan", "saran", "peringatan", "model"]:
        assert k in r
    assert r["status"] in {"rendah", "normal", "tinggi"}
    assert {e["kelompok"] for e in r["penjelasan"]} == set(FEATURE_GROUPS)


def test_interval_is_consistent(pred):
    r = pred.predict(BASE)
    lo, hi = r["rentang_wh"]
    assert 0 <= lo <= r["prediksi_wh"] <= hi


def test_higher_current_usage_raises_forecast(pred):
    low = pred.predict({**BASE, "daya_sekarang_w": 100, "daya_1jam_w": 100})["prediksi_wh"]
    high = pred.predict({**BASE, "daya_sekarang_w": 2500, "daya_1jam_w": 2500})["prediksi_wh"]
    assert high > low


@pytest.mark.parametrize("bad", [
    {"daya_sekarang_w": "abc"}, {"daya_sekarang_w": -5}, {"rh_luar": 140}, {"waktu": "kemarin"}, {"suhu_luar_c": None},
])
def test_invalid_input_rejected(pred, bad):
    with pytest.raises(InputError):
        pred.predict({**BASE, **bad})


def test_out_of_range_gives_warning(pred):
    r = pred.predict({**BASE, "daya_sekarang_w": 15000})
    assert any("luar rentang" in w for w in r["peringatan"])


def test_hourly_profile_present(pred):
    pf = pred.predict(BASE)["profil_jam"]
    assert pf["jam"] == 19 and len(pf["median"]) == 24 and len(pf["p25"]) == 24 and len(pf["p75"]) == 24
    assert all(a <= b <= c for a, b, c in zip(pf["p25"], pf["median"], pf["p75"]) if a is not None)
