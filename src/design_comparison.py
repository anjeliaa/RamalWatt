"""Perbandingan dua alternatif rancangan (bukti untuk memilih desain).

Alternatif A: regresi angka Wh/jam, lalu status (rendah/sedang/tinggi) diturunkan dari angka itu.
Alternatif B: klasifikasi langsung 3 kelas beban (rendah/sedang/tinggi).
Ambang kelas = tertil target data latih (sama untuk kedua alternatif). Dievaluasi pada data uji.
"""
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score

from .config import BUNDLE_PATH, FEATURES, SEED, TAB_DIR
from .data import load_clean
from .features import build_dataset, chronological_split


def run():
    ds = build_dataset(load_clean())
    tr, va, te = chronological_split(len(ds))
    X, y = ds[FEATURES], ds["target"]
    t1, t2 = np.quantile(y.iloc[tr], [1 / 3, 2 / 3])
    to_cls = lambda v: np.digitize(v, [t1, t2])
    bundle = joblib.load(BUNDLE_PATH)

    cls_true = to_cls(y.iloc[te])
    cls_a = to_cls(bundle["model"].predict(X.iloc[te]))
    clf = RandomForestClassifier(n_estimators=200, min_samples_leaf=60, random_state=SEED, n_jobs=-1)
    clf.fit(X.iloc[tr], to_cls(y.iloc[tr]))
    cls_b = clf.predict(X.iloc[te])

    rows = []
    for name, pred, kel in [("A: regresi lalu ambang", cls_a, "memberi angka Wh + rentang + status"),
                            ("B: klasifikasi langsung", cls_b, "hanya memberi kelas")]:
        rows.append({
            "alternatif": name, "akurasi": accuracy_score(cls_true, pred),
            "F1_makro": f1_score(cls_true, pred, average="macro"),
            "salah_ekstrem(rendah<->tinggi)": float(np.mean(np.abs(cls_true - pred) == 2)),
            "keluaran": kel,
        })
    out = pd.DataFrame(rows).round(3)
    out.to_csv(TAB_DIR / "perbandingan_desain.csv", index=False)
    print(f"Ambang tertil: {t1:.0f} dan {t2:.0f} Wh/jam"); print(out.to_string(index=False))
    return out


if __name__ == "__main__":
    run()
