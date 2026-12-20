"""Lapisan prediksi yang dipakai aplikasi web: validasi input -> prediksi -> rentang -> status -> penjelasan -> saran."""
from datetime import datetime

import joblib
import numpy as np

from .config import BUNDLE_PATH, GROUP_LABELS, HORIZON
from .explain import group_contributions
from .features import time_features

W_PER_WH10 = HORIZON  # 1 Wh per 10 menit = 6 W rata-rata

# key input -> (label, satuan, batas fisik min, max)
INPUT_SPEC = {
    "daya_sekarang_w": ("Daya alat listrik sekarang (10 menit terakhir)", "W", 0, 20000),
    "daya_1jam_w": ("Rata-rata daya 1 jam terakhir", "W", 0, 20000),
    "daya_3jam_w": ("Rata-rata daya 3 jam terakhir", "W", 0, 20000),
    "daya_24jam_w": ("Rata-rata daya 24 jam terakhir", "W", 0, 20000),
    "lampu_1jam_w": ("Rata-rata daya lampu 1 jam terakhir", "W", 0, 2000),
    "suhu_luar_c": ("Suhu luar", "°C", -40, 55),
    "rh_luar": ("Kelembapan luar", "%", 0, 100),
    "suhu_dalam_c": ("Suhu ruang tamu", "°C", 0, 45),
    "rh_dalam": ("Kelembapan ruang tamu", "%", 0, 100),
}

SARAN_FAKTOR = {
    "pemakaian_terkini": "Pemakaian saat ini yang sedang tinggi ikut mendorong perkiraan. Periksa alat berdaya besar yang menyala bersamaan.",
    "pola_jam_hari": "Pola beberapa jam terakhir menunjukkan hari yang padat. Tunda pekerjaan listrik yang tidak mendesak.",
    "waktu": "Jam dan jenis hari ini biasanya termasuk waktu sibuk. Geser alat berdaya besar ke jam lain bila bisa.",
    "cuaca_luar": "Kondisi cuaca saat ini berkaitan dengan pemakaian lebih tinggi pada data latih.",
    "lampu": "Pemakaian lampu saat ini berkaitan dengan pemakaian lebih tinggi. Matikan lampu di ruangan yang kosong.",
    "ruang_tamu": "Kondisi ruang tamu saat ini berkaitan dengan pemakaian lebih tinggi pada data latih.",
}


class InputError(ValueError):
    def __init__(self, errors):
        super().__init__("; ".join(errors))
        self.errors = errors


class Predictor:
    def __init__(self, bundle: dict):
        self.b = bundle
        self.features = bundle["features"]
        self.model = bundle["model"]

    @classmethod
    def load(cls, path=BUNDLE_PATH):
        return cls(joblib.load(path))

    # ---- validasi & konversi
    def parse(self, inp: dict):
        errors, vals = [], {}
        for key, (label, unit, lo, hi) in INPUT_SPEC.items():
            raw = inp.get(key)
            try:
                v = float(raw)
                if not np.isfinite(v):
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{label}: isi dengan angka.")
                continue
            if not lo <= v <= hi:
                errors.append(f"{label}: harus antara {lo} dan {hi} {unit}.")
            vals[key] = v
        try:
            ts = datetime.fromisoformat(str(inp.get("waktu")))
        except (TypeError, ValueError):
            errors.append("Waktu: isi tanggal dan jam yang valid.")
            ts = None
        if errors:
            raise InputError(errors)
        return vals, ts

    def vector(self, vals, ts):
        s, c, wk = time_features(ts.hour + ts.minute / 60.0, ts.weekday())
        feat = {
            "app_now": vals["daya_sekarang_w"] / W_PER_WH10,
            "app_mean_1h": vals["daya_1jam_w"] / W_PER_WH10,
            "app_mean_3h": vals["daya_3jam_w"] / W_PER_WH10,
            "app_mean_24h": vals["daya_24jam_w"] / W_PER_WH10,
            "lights_mean_1h": vals["lampu_1jam_w"] / W_PER_WH10,
            "hour_sin": float(s), "hour_cos": float(c), "is_weekend": int(wk),
            "T_out": vals["suhu_luar_c"], "RH_out": vals["rh_luar"],
            "T_in": vals["suhu_dalam_c"], "RH_in": vals["rh_dalam"],
        }
        return np.array([feat[f] for f in self.features], dtype=float), feat

    # ---- prediksi lengkap
    def predict(self, inp: dict) -> dict:
        vals, ts = self.parse(inp)
        x, feat = self.vector(vals, ts)
        base, contrib = group_contributions(self.model, x, self.b["reference_rows"], self.features,
                                            self.b["feature_groups"])
        pred = max(0.0, base)
        cal = self.b["interval"]
        k = int(np.digitize([pred], cal["edges"])[0])
        lo = max(0.0, pred + cal["q_lo"][k])
        hi = pred + cal["q_hi"][k]

        ref = np.asarray(self.b["hourly_reference"].get(f"{ts.hour}_{feat['is_weekend']}", []))
        if len(ref):
            pct = float(np.searchsorted(ref, pred) / len(ref) * 100)
            tipikal = float(np.median(ref))
        else:
            pct, tipikal = 50.0, pred
        status = "tinggi" if pct >= 75 else "rendah" if pct <= 25 else "normal"

        warnings = self._range_warnings(feat)
        explanation = [
            {"kelompok": g, "label": GROUP_LABELS[g], "pengaruh_wh": round(v, 1),
             "nilai": self._describe(g, vals, ts)}
            for g, v in sorted(contrib.items(), key=lambda kv: -abs(kv[1]))
        ]
        return {
            "prediksi_wh": round(pred, 1),
            "rentang_wh": [round(lo, 1), round(hi, 1)],
            "level_rentang": cal["level"],
            "tipikal_wh": round(tipikal, 1),
            "persentil_jam_ini": round(pct, 1),
            "profil_jam": self._profile(ts.hour, int(feat["is_weekend"])),
            "status": status,
            "penjelasan": explanation,
            "saran": self._advice(status, pct, explanation, lo, hi, pred, warnings),
            "peringatan": warnings,
            "model": self.b["model_name"],
        }

    def _profile(self, hour, weekend):
        """Pola biasa per jam (median, persentil 25 dan 75 dari target data latih) untuk jenis hari yang sama."""
        med, p25, p75 = [], [], []
        for h in range(24):
            arr = np.asarray(self.b["hourly_reference"].get(f"{h}_{weekend}", []))
            if len(arr):
                med.append(round(float(np.median(arr)), 1))
                p25.append(round(float(np.percentile(arr, 25)), 1))
                p75.append(round(float(np.percentile(arr, 75)), 1))
            else:
                med.append(None); p25.append(None); p75.append(None)
        return {"jam": hour, "akhir_pekan": bool(weekend), "median": med, "p25": p25, "p75": p75}

    def _range_warnings(self, feat):
        names = {"app_now": "daya sekarang", "app_mean_1h": "rata-rata 1 jam", "app_mean_3h": "rata-rata 3 jam",
                 "app_mean_24h": "rata-rata 24 jam", "lights_mean_1h": "daya lampu", "T_out": "suhu luar",
                 "RH_out": "kelembapan luar", "T_in": "suhu ruang tamu", "RH_in": "kelembapan ruang tamu"}
        out = []
        for f, label in names.items():
            lo, hi, _ = self.b["feature_ranges"][f]
            if not lo <= feat[f] <= hi:
                out.append(f"Nilai {label} berada di luar rentang data latih; perkiraan kurang andal.")
        return out

    @staticmethod
    def _describe(group, v, ts):
        hari = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"][ts.weekday()]
        return {
            "pemakaian_terkini": f"{v['daya_sekarang_w']:.0f} W sekarang, {v['daya_1jam_w']:.0f} W rata-rata 1 jam",
            "pola_jam_hari": f"{v['daya_3jam_w']:.0f} W (3 jam), {v['daya_24jam_w']:.0f} W (24 jam)",
            "lampu": f"{v['lampu_1jam_w']:.0f} W rata-rata 1 jam",
            "waktu": f"{hari}, pukul {ts.strftime('%H:%M')}",
            "cuaca_luar": f"{v['suhu_luar_c']:.1f} °C, kelembapan {v['rh_luar']:.0f}%",
            "ruang_tamu": f"{v['suhu_dalam_c']:.1f} °C, kelembapan {v['rh_dalam']:.0f}%",
        }[group]

    @staticmethod
    def _advice(status, pct, explanation, lo, hi, pred, warnings):
        tips = []
        if status == "tinggi":
            tips.append(f"Perkiraan lebih tinggi dari sekitar {pct:.0f}% pemakaian pada jam yang sama di data latih.")
            top = next((e for e in explanation if e["pengaruh_wh"] > 0), None)
            if top:
                tips.append(SARAN_FAKTOR[top["kelompok"]])
        elif status == "rendah":
            tips.append(f"Perkiraan lebih rendah dari sekitar {100 - pct:.0f}% pemakaian pada jam yang sama di data latih.")
            tips.append("Waktu yang baik untuk menjalankan pekerjaan listrik terjadwal, bila diperlukan.")
        else:
            tips.append("Perkiraan berada dalam kisaran biasa untuk jam ini. Tidak perlu tindakan khusus.")
        if pred > 0 and (hi - lo) / max(pred, 1) > 1.0:
            tips.append("Rentang ketidakpastian lebar. Jangan mengandalkan angka tunggal.")
        return tips
