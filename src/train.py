"""Pelatihan, tuning, seleksi model, dan penyimpanan artefak.

Alur (semua pemisahan kronologis, tanpa pengacakan):
  1. bangun fitur -> bagi train / val / test
  2. evaluasi 2 baseline
  3. tuning Ridge & Random Forest dengan TimeSeriesSplit pada data latih saja
  4. pilih model berdasarkan MAE data validasi (data uji tidak dipakai untuk memilih)
  5. kalibrasi rentang prediksi dari residual validasi
  6. laporkan hasil akhir pada data uji
"""
import json
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from .config import (BUNDLE_PATH, DATA_PROCESSED, FEATURE_GROUPS, FEATURES, GAP, INTERVAL_LEVEL,
                     METADATA_PATH, MODELS_DIR, SEED, TAB_DIR)
from .data import load_clean, load_raw, save_quality_report
from .features import build_dataset, chronological_split
from .metrics import MeanBaseline, PersistenceBaseline, regression_metrics

N_BINS = 3  # jumlah kelompok prediksi untuk kalibrasi rentang


def make_ridge():
    return Pipeline([("scaler", StandardScaler()), ("model", Ridge())])


def calibrate_intervals(y_val, p_val, level=INTERVAL_LEVEL):
    """Rentang prediksi berbasis residual validasi per kelompok besar prediksi.

    Galat membesar bila konsumsi tinggi, jadi satu lebar rentang untuk semua kasus tidak adil.
    """
    lo_q, hi_q = (1 - level) / 2, 1 - (1 - level) / 2
    edges = np.quantile(p_val, np.linspace(0, 1, N_BINS + 1)[1:-1])
    bins = np.digitize(p_val, edges)
    res = np.asarray(y_val) - np.asarray(p_val)
    q_lo = [float(np.quantile(res[bins == b], lo_q)) for b in range(N_BINS)]
    q_hi = [float(np.quantile(res[bins == b], hi_q)) for b in range(N_BINS)]
    return {"level": level, "edges": [float(e) for e in edges], "q_lo": q_lo, "q_hi": q_hi}


def apply_intervals(p, cal):
    p = np.asarray(p, dtype=float)
    b = np.digitize(p, cal["edges"])
    lo = np.maximum(0.0, p + np.asarray(cal["q_lo"])[b])
    hi = p + np.asarray(cal["q_hi"])[b]
    return lo, hi


def hourly_reference(ds_train: pd.DataFrame) -> dict:
    """Distribusi target data latih per (jam, akhir pekan) untuk menilai 'tinggi/rendah untuk jam ini'."""
    ref = {}
    for (h, w), g in ds_train.groupby(["hour", "is_weekend"]):
        ref[f"{int(h)}_{int(w)}"] = np.sort(g["target"].to_numpy()).round(1).tolist()
    return ref


def run(fast: bool = False, verbose: bool = True):
    t0 = time.time()
    log = print if verbose else (lambda *a, **k: None)
    MODELS_DIR.mkdir(exist_ok=True, parents=True)
    TAB_DIR.mkdir(exist_ok=True, parents=True)

    raw = load_raw()
    save_quality_report(raw)
    ds = build_dataset(load_clean())
    DATA_PROCESSED.parent.mkdir(exist_ok=True, parents=True)
    ds.round(4).to_csv(DATA_PROCESSED)

    tr, va, te = chronological_split(len(ds))
    X, y = ds[FEATURES], ds["target"]
    Xtr, ytr, Xva, yva, Xte, yte = X.iloc[tr], y.iloc[tr], X.iloc[va], y.iloc[va], X.iloc[te], y.iloc[te]
    log(f"train={len(tr)} val={len(va)} test={len(te)}")

    cv = TimeSeriesSplit(n_splits=5, gap=GAP)
    candidates = {}

    # --- Baseline
    for b in (MeanBaseline(), PersistenceBaseline()):
        candidates[b.name] = b.fit(Xtr, ytr)

    # --- Ridge
    grid_r = {"model__alpha": [1, 10, 100, 1000, 10000]}
    gs_r = GridSearchCV(make_ridge(), grid_r, cv=cv, scoring="neg_mean_absolute_error", n_jobs=-1)
    gs_r.fit(Xtr, ytr)
    candidates["Ridge Regression"] = gs_r.best_estimator_
    log("Ridge terbaik:", gs_r.best_params_, "CV MAE", -gs_r.best_score_)

    # --- Random Forest (grid dengan 100 pohon, model akhir 200 pohon)
    grid_rf = {"min_samples_leaf": [30, 120], "max_features": [0.5, 1.0]} if fast else \
              {"min_samples_leaf": [30, 60, 120], "max_features": [0.5, 1.0]}
    gs_f = GridSearchCV(RandomForestRegressor(n_estimators=100, random_state=SEED, n_jobs=-1),
                        grid_rf, cv=cv, scoring="neg_mean_absolute_error", n_jobs=1)
    gs_f.fit(Xtr, ytr)
    log("RF terbaik:", gs_f.best_params_, "CV MAE", -gs_f.best_score_)
    rf = RandomForestRegressor(n_estimators=100 if fast else 200, random_state=SEED, n_jobs=-1,
                               **gs_f.best_params_).fit(Xtr, ytr)
    candidates["Random Forest"] = rf

    pd.DataFrame(gs_r.cv_results_)[["params", "mean_test_score", "std_test_score"]].assign(
        MAE_cv=lambda d: -d["mean_test_score"]).to_csv(TAB_DIR / "tuning_ridge.csv", index=False)
    pd.DataFrame(gs_f.cv_results_)[["params", "mean_test_score", "std_test_score"]].assign(
        MAE_cv=lambda d: -d["mean_test_score"]).to_csv(TAB_DIR / "tuning_random_forest.csv", index=False)

    # --- Evaluasi semua kandidat
    rows, preds_val, preds_te = [], {}, {}
    for name, m in candidates.items():
        pv, pt = np.asarray(m.predict(Xva)), np.asarray(m.predict(Xte))
        preds_val[name], preds_te[name] = pv, pt
        mv, mt = regression_metrics(yva, pv), regression_metrics(yte, pt)
        rows.append({"model": name, "jenis": "baseline" if "Baseline" in name else "ML",
                     **{f"val_{k}": v for k, v in mv.items()}, **{f"uji_{k}": v for k, v in mt.items()}})
    metrics = pd.DataFrame(rows)
    metrics.to_csv(TAB_DIR / "metrik_model.csv", index=False)
    log(metrics.round(3).to_string(index=False))

    # --- Seleksi pada validasi (hanya model ML)
    ml = metrics[metrics["jenis"] == "ML"].sort_values("val_MAE")
    best_name = ml.iloc[0]["model"]
    best = candidates[best_name]
    log("Model terpilih:", best_name)

    cal = calibrate_intervals(yva, preds_val[best_name])
    lo, hi = apply_intervals(preds_te[best_name], cal)
    coverage = float(np.mean((yte.to_numpy() >= lo) & (yte.to_numpy() <= hi)))
    log(f"Cakupan rentang {int(INTERVAL_LEVEL*100)}% pada uji: {coverage:.3f}")

    pred_table = pd.DataFrame({"waktu": Xte.index, "aktual": yte.to_numpy(), "hour": ds["hour"].iloc[te].to_numpy()})
    for name, p in preds_te.items():
        pred_table[name] = p
    pred_table["rentang_bawah"], pred_table["rentang_atas"] = lo, hi
    num = pred_table.select_dtypes("number").columns
    pred_table[num] = pred_table[num].round(2)
    pred_table.to_csv(TAB_DIR / "prediksi_uji.csv", index=False)

    rng = np.random.RandomState(SEED)
    ref_rows = Xtr.iloc[rng.choice(len(Xtr), size=64, replace=False)].to_numpy()

    bundle = {
        "model_name": best_name, "model": best, "features": FEATURES, "feature_groups": FEATURE_GROUPS,
        "interval": cal, "hourly_reference": hourly_reference(ds.iloc[tr]),
        "reference_rows": ref_rows,
        "feature_ranges": {f: [float(Xtr[f].min()), float(Xtr[f].max()), float(Xtr[f].median())] for f in FEATURES},
    }
    joblib.dump(bundle, BUNDLE_PATH, compress=3)

    meta = {
        "model_terpilih": best_name,
        "alasan_pemilihan": "MAE validasi terendah di antara model ML; data uji tidak dipakai memilih.",
        "parameter_terbaik": {"Ridge Regression": gs_r.best_params_, "Random Forest": gs_f.best_params_},
        "pembagian": {
            "train": [str(Xtr.index[0]), str(Xtr.index[-1]), len(tr)],
            "val": [str(Xva.index[0]), str(Xva.index[-1]), len(va)],
            "uji": [str(Xte.index[0]), str(Xte.index[-1]), len(te)],
            "gap_langkah": GAP,
        },
        "metrik": metrics.round(4).to_dict(orient="records"),
        "rentang_prediksi": {"level": INTERVAL_LEVEL, "cakupan_uji": round(coverage, 4)},
        "target": "Energi alat listrik (Wh) pada 1 jam ke depan = jumlah Appliances t+10..t+60 menit",
        "fitur": FEATURES, "seed": SEED,
        "waktu_latih_detik": round(time.time() - t0, 1),
    }
    METADATA_PATH.write_text(json.dumps(meta, indent=2, ensure_ascii=False))
    log(f"Selesai dalam {time.time()-t0:.0f} detik. Ukuran model: {BUNDLE_PATH.stat().st_size/1e6:.1f} MB")
    return meta


if __name__ == "__main__":
    run()
