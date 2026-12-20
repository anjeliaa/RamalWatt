"""Ambil contoh nyata dari DATA UJI untuk dimuat di antarmuka (beserta nilai aktualnya)."""
import json

import numpy as np

from .config import EXAMPLES_PATH, FEATURES
from .data import load_clean
from .features import build_dataset, chronological_split

HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]


def run(n_per_level=3, min_gap_hours=12):
    ds = build_dataset(load_clean())
    _, _, te = chronological_split(len(ds))
    t = ds.iloc[te]
    order = t["target"].rank(pct=True)
    quantiles = [0.08, 0.2, 0.32, 0.45, 0.5, 0.55, 0.7, 0.88, 0.97]
    chosen, taken = [], []
    for q in quantiles:
        cand = (order - q).abs().sort_values().index
        for ts in cand:
            if all(abs((ts - o).total_seconds()) > min_gap_hours * 3600 for o in taken):
                taken.append(ts); chosen.append(ts); break
    chosen.sort()
    out = []
    for i, ts in enumerate(chosen, 1):
        r = t.loc[ts]
        out.append({
            "id": i,
            "label": f"{HARI[ts.dayofweek]}, {ts.strftime('%d %b %Y, %H:%M')}",
            "waktu": ts.strftime("%Y-%m-%dT%H:%M"),
            "aktual_wh": round(float(r["target"]), 1),
            "inputs": {
                "daya_sekarang_w": round(float(r["app_now"]) * 6, 1),
                "daya_1jam_w": round(float(r["app_mean_1h"]) * 6, 1),
                "daya_3jam_w": round(float(r["app_mean_3h"]) * 6, 1),
                "daya_24jam_w": round(float(r["app_mean_24h"]) * 6, 1),
                "lampu_1jam_w": round(float(r["lights_mean_1h"]) * 6, 1),
                "suhu_luar_c": round(float(r["T_out"]), 1),
                "rh_luar": round(float(r["RH_out"]), 1),
                "suhu_dalam_c": round(float(r["T_in"]), 1),
                "rh_dalam": round(float(r["RH_in"]), 1),
            },
        })
    EXAMPLES_PATH.parent.mkdir(parents=True, exist_ok=True)
    EXAMPLES_PATH.write_text(json.dumps(out, indent=2, ensure_ascii=False))
    print(f"{len(out)} contoh disimpan ke {EXAMPLES_PATH}")
    return out


if __name__ == "__main__":
    run()
