import pytest

from app.server import create_app


@pytest.fixture(scope="module")
def client():
    return create_app().test_client()


PAYLOAD = {"waktu": "2016-05-20T19:00", "daya_sekarang_w": 600, "daya_1jam_w": 900, "daya_3jam_w": 700,
           "daya_24jam_w": 580, "lampu_1jam_w": 30, "suhu_luar_c": 12, "rh_luar": 70, "suhu_dalam_c": 21, "rh_dalam": 40}


def test_index_served(client):
    r = client.get("/")
    assert r.status_code == 200 and b"RamalWatt" in r.data


def test_info(client):
    j = client.get("/api/info").get_json()
    assert j["model"] and "rentang_latih" in j and j["mae_uji"] > 0
    assert len(j["metrik"]) == 4


def test_examples(client):
    ex = client.get("/api/contoh").get_json()
    assert len(ex) >= 5 and {"waktu", "inputs", "aktual_wh"} <= set(ex[0])


def test_predict_ok(client):
    r = client.post("/api/prediksi", json=PAYLOAD)
    assert r.status_code == 200 and r.get_json()["prediksi_wh"] > 0


def test_predict_validation_error(client):
    r = client.post("/api/prediksi", json={**PAYLOAD, "rh_luar": 500})
    assert r.status_code == 400 and r.get_json()["galat"]


def test_predict_non_json(client):
    assert client.post("/api/prediksi", data="bukan json").status_code == 400
