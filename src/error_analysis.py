"""Analisis galat model pada data uji: per jam, per tingkat beban, kasus terburuk, kepentingan fitur, cakupan rentang."""
import json

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.inspection import permutation_importance

from .config import BUNDLE_PATH, FEATURES, FIG_DIR, METADATA_PATH, SEED, TAB_DIR
from .data import load_clean
from .features import build_dataset, chronological_split
from .plotstyle import AMBER, BLUE, GREY, INK, TEAL

MEAN, PERS = "Baseline rata-rata", "Baseline persistensi"


def load_predictions():
    meta = json.loads(METADATA_PATH.read_text())
    pt = pd.read_csv(TAB_DIR / "prediksi_uji.csv", parse_dates=["waktu"])
    return pt, meta["model_terpilih"], meta


def fig_pred_vs_actual(pt, name):
    fig, ax = plt.subplots(figsize=(5.4, 5))
    ax.scatter(pt["aktual"], pt[name], s=7, alpha=0.35, color=TEAL)
    m = max(pt["aktual"].max(), pt[name].max())
    ax.plot([0, m], [0, m], color=AMBER, lw=2, label="Prediksi sempurna")
    ax.set(title=f"Prediksi vs aktual ({name})", xlabel="Aktual (Wh/jam)", ylabel="Prediksi (Wh/jam)")
    ax.legend()
    return fig


def fig_error_by_hour(pt, name):
    g = pd.DataFrame({
        "Model": (pt["aktual"] - pt[name]).abs().groupby(pt["hour"]).mean(),
        "Persistensi": (pt["aktual"] - pt[PERS]).abs().groupby(pt["hour"]).mean(),
        "Rata-rata": (pt["aktual"] - pt[MEAN]).abs().groupby(pt["hour"]).mean(),
    })
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ax.plot(g.index, g["Rata-rata"], color=GREY, lw=1.5, label="Baseline rata-rata")
    ax.plot(g.index, g["Persistensi"], color=BLUE, lw=1.5, label="Baseline persistensi")
    ax.plot(g.index, g["Model"], color=TEAL, lw=2.8, label=name)
    ax.set(title="Galat absolut rata-rata menurut jam", xlabel="Jam", ylabel="MAE (Wh/jam)", xticks=range(0, 24, 2))
    ax.legend(ncol=3)
    return fig, g


def table_error_by_level(pt, name, n=5):
    d = pt.copy()
    d["kelompok_aktual"] = pd.qcut(d["aktual"], n, duplicates="drop")
    d["galat"] = d[name] - d["aktual"]
    t = d.groupby("kelompok_aktual", observed=True).agg(
        n=("aktual", "size"), aktual_rata2=("aktual", "mean"), prediksi_rata2=(name, "mean"),
        bias=("galat", "mean"), MAE=("galat", lambda s: s.abs().mean()),
        cakupan_rentang=("aktual", lambda s: np.nan)).drop(columns="cakupan_rentang")
    d["dalam_rentang"] = (d["aktual"] >= d["rentang_bawah"]) & (d["aktual"] <= d["rentang_atas"])
    t["cakupan_rentang"] = d.groupby("kelompok_aktual", observed=True)["dalam_rentang"].mean()
    return t.reset_index().astype({"kelompok_aktual": str})


def fig_error_by_level(tab):
    fig, ax = plt.subplots(figsize=(7, 3.8))
    x = np.arange(len(tab))
    ax.bar(x - 0.2, tab["MAE"], 0.4, color=TEAL, label="MAE")
    ax.bar(x + 0.2, tab["bias"], 0.4, color=AMBER, label="Bias (prediksi - aktual)")
    ax.axhline(0, color=INK, lw=0.8)
    ax.set(xticks=x, xticklabels=[f"K{i+1}" for i in x], xlabel="Kelompok beban aktual (K1 terendah, K5 tertinggi)",
           ylabel="Wh/jam", title="Model meremehkan lonjakan dan melebihkan beban rendah")
    ax.legend()
    return fig


def fig_timeline(pt, name, days=3):
    mid = len(pt) // 2
    seg = pt.iloc[mid:mid + days * 144]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.fill_between(seg["waktu"], seg["rentang_bawah"], seg["rentang_atas"], color=TEAL, alpha=0.15, label="Rentang 80%")
    ax.plot(seg["waktu"], seg["aktual"], color=INK, lw=1.2, label="Aktual")
    ax.plot(seg["waktu"], seg[name], color=AMBER, lw=2, label="Prediksi")
    ax.set(title=f"Contoh {days} hari pada data uji", ylabel="Wh pada 1 jam ke depan")
    ax.legend(ncol=3)
    fig.autofmt_xdate()
    return fig


def worst_cases(pt, name, ds_test, k=10):
    d = pt.assign(galat=pt[name] - pt["aktual"], galat_abs=(pt[name] - pt["aktual"]).abs()).nlargest(k, "galat_abs")
    d = d.merge(ds_test[["app_now", "app_mean_1h", "app_mean_3h"]].reset_index().rename(columns={"date": "waktu"}), on="waktu")
    d = d[["waktu", "aktual", name, "galat", "app_now", "app_mean_1h", "app_mean_3h"]]
    num = d.select_dtypes("number").columns
    d[num] = d[num].round(1)
    return d


def permutation_table(bundle, Xte, yte):
    r = permutation_importance(bundle["model"], Xte, yte, scoring="neg_mean_absolute_error",
                               n_repeats=10, random_state=SEED, n_jobs=1)
    return pd.DataFrame({"fitur": FEATURES, "kenaikan_MAE": r.importances_mean, "std": r.importances_std}
                        ).sort_values("kenaikan_MAE", ascending=False)


def fig_permutation(tab):
    t = tab.iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(t["fitur"], t["kenaikan_MAE"], xerr=t["std"], color=TEAL)
    ax.set(title="Kepentingan fitur (permutasi pada data uji)", xlabel="Kenaikan MAE bila fitur diacak (Wh/jam)")
    return fig


def run():
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    pt, name, meta = load_predictions()
    bundle = joblib.load(BUNDLE_PATH)
    ds = build_dataset(load_clean())
    _, _, te = chronological_split(len(ds))
    dte = ds.iloc[te]

    outs = {"galat_1_prediksi_vs_aktual": fig_pred_vs_actual(pt, name)}
    f, by_hour = fig_error_by_hour(pt, name); outs["galat_2_per_jam"] = f
    by_level = table_error_by_level(pt, name); outs["galat_3_per_tingkat_beban"] = fig_error_by_level(by_level)
    outs["galat_4_contoh_runtun_waktu"] = fig_timeline(pt, name)
    perm = permutation_table(bundle, dte[FEATURES], dte["target"]); outs["galat_5_kepentingan_fitur"] = fig_permutation(perm)
    for n, fg in outs.items():
        fg.savefig(FIG_DIR / f"{n}.png"); plt.close(fg)

    by_hour.round(1).to_csv(TAB_DIR / "galat_per_jam.csv")
    by_level.round(3).to_csv(TAB_DIR / "galat_per_tingkat_beban.csv", index=False)
    perm.round(3).to_csv(TAB_DIR / "kepentingan_fitur_permutasi.csv", index=False)
    worst = worst_cases(pt, name, dte); worst.to_csv(TAB_DIR / "kasus_galat_terbesar.csv", index=False)
    print(by_level.round(2).to_string(index=False)); print(perm.round(2).head(6).to_string(index=False)); print(worst.head(5).to_string(index=False))
    print(by_hour.round(0).T.to_string())


if __name__ == "__main__":
    run()
