"""Server Flask minimal: menyajikan UI HTML statis dan 3 endpoint JSON.

Jalankan dari akar repo:  python -m app.server
"""
import json
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

from src.config import EXAMPLES_PATH, METADATA_PATH
from src.predictor import INPUT_SPEC, InputError, Predictor, W_PER_WH10

STATIC = Path(__file__).parent / "static"

# key input UI -> fitur model (untuk menampilkan rentang data latih di UI)
UI_TO_FEATURE = {
    "daya_sekarang_w": ("app_now", W_PER_WH10), "daya_1jam_w": ("app_mean_1h", W_PER_WH10),
    "daya_3jam_w": ("app_mean_3h", W_PER_WH10), "daya_24jam_w": ("app_mean_24h", W_PER_WH10),
    "lampu_1jam_w": ("lights_mean_1h", W_PER_WH10), "suhu_luar_c": ("T_out", 1), "rh_luar": ("RH_out", 1),
    "suhu_dalam_c": ("T_in", 1), "rh_dalam": ("RH_in", 1),
}


def create_app(predictor: Predictor | None = None) -> Flask:
    app = Flask(__name__, static_folder=str(STATIC), static_url_path="/static")
    pred = predictor or Predictor.load()

    @app.get("/")
    def index():
        return send_from_directory(STATIC, "index.html")

    @app.get("/api/info")
    def info():
        meta = json.loads(METADATA_PATH.read_text())
        ranges = {}
        for key, (feat, k) in UI_TO_FEATURE.items():
            lo, hi, med = pred.b["feature_ranges"][feat]
            ranges[key] = {"min": round(lo * k, 1), "max": round(hi * k, 1), "median": round(med * k, 1)}
        fields = {k: {"label": v[0], "satuan": v[1], "batas_min": v[2], "batas_max": v[3]} for k, v in INPUT_SPEC.items()}
        chosen = next(m for m in meta["metrik"] if m["model"] == meta["model_terpilih"])
        persist = next(m for m in meta["metrik"] if m["model"] == "Baseline persistensi")
        return jsonify({
            "model": meta["model_terpilih"], "target": meta["target"], "pembagian": meta["pembagian"],
            "mae_uji": round(chosen["uji_MAE"], 1), "mae_persistensi": round(persist["uji_MAE"], 1),
            "r2_uji": round(chosen["uji_R2"], 3), "cakupan_rentang": meta["rentang_prediksi"],
            "rentang_latih": ranges, "kolom": fields,
            "metrik": [{"model": m["model"], "jenis": m["jenis"], "uji_MAE": round(m["uji_MAE"], 1),
                        "uji_R2": round(m["uji_R2"], 3)} for m in meta["metrik"]],
        })

    @app.get("/api/contoh")
    def contoh():
        return send_from_directory(EXAMPLES_PATH.parent, EXAMPLES_PATH.name)

    @app.post("/api/prediksi")
    def prediksi():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            return jsonify({"galat": ["Permintaan harus berupa JSON."]}), 400
        try:
            return jsonify(pred.predict(payload))
        except InputError as e:
            return jsonify({"galat": e.errors}), 400

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, debug=False)
