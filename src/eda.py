"""Analisis data eksploratif: setiap fungsi mengembalikan Figure agar bisa dipakai di notebook maupun disimpan."""
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from .config import FEATURES, FIG_DIR, TAB_DIR
from .data import load_clean, load_raw, save_quality_report
from .features import build_dataset
from .plotstyle import AMBER, BLUE, GREY, TEAL

HARI = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]


def fig_distribusi(df):
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
    ax[0].hist(df["Appliances"], bins=60, color=TEAL)
    ax[0].axvline(df["Appliances"].median(), color=AMBER, lw=2, label=f"median {df['Appliances'].median():.0f}")
    ax[0].axvline(df["Appliances"].mean(), color=BLUE, lw=2, label=f"rata-rata {df['Appliances'].mean():.0f}")
    ax[0].set(title="Sebaran konsumsi per 10 menit", xlabel="Wh per 10 menit", ylabel="Jumlah pengamatan")
    ax[0].legend()
    ax[1].hist(df["Appliances"], bins=np.logspace(1, np.log10(df["Appliances"].max()), 50), color=TEAL)
    ax[1].set_xscale("log")
    ax[1].set(title="Skala logaritmik: ekor kanan panjang", xlabel="Wh per 10 menit (log)", ylabel="")
    return fig


def fig_tren_harian(df):
    daily = df["Appliances"].resample("D").sum() / 1000.0
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.plot(daily.index, daily.values, color=GREY, lw=1, label="Total harian")
    ax.plot(daily.index, daily.rolling(7, center=True).mean(), color=TEAL, lw=2.5, label="Rata-rata 7 hari")
    ax.set(title="Konsumsi alat listrik per hari", ylabel="kWh per hari")
    ax.legend()
    return fig


def fig_profil_jam(df):
    d = df.assign(jam=df.index.hour, akhir_pekan=df.index.dayofweek >= 5)
    fig, ax = plt.subplots(figsize=(10, 3.8))
    for flag, color, label in [(False, TEAL, "Hari kerja"), (True, AMBER, "Akhir pekan")]:
        g = d[d["akhir_pekan"] == flag].groupby("jam")["Appliances"]
        ax.plot(g.mean().index, g.mean().values, color=color, lw=2.5, label=f"{label} (rata-rata)")
        ax.fill_between(g.mean().index, g.quantile(0.25), g.quantile(0.75), color=color, alpha=0.15)
    ax.set(title="Pola harian: pemakaian naik pagi dan puncak di sore-malam", xlabel="Jam", ylabel="Wh per 10 menit",
           xticks=range(0, 24, 2))
    ax.legend()
    return fig


def fig_heatmap(df):
    piv = df.assign(h=df.index.hour, d=df.index.dayofweek).pivot_table(
        index="d", columns="h", values="Appliances", aggfunc="mean")
    fig, ax = plt.subplots(figsize=(10, 3.4))
    im = ax.imshow(piv.values, aspect="auto", cmap="YlGnBu")
    ax.set(yticks=range(7), yticklabels=HARI, xticks=range(0, 24, 2), title="Rata-rata konsumsi menurut hari dan jam",
           xlabel="Jam")
    ax.grid(False)
    fig.colorbar(im, ax=ax, label="Wh per 10 menit", fraction=0.025, pad=0.02)
    return fig


def corr_table(ds):
    c = ds[FEATURES + ["target"]].corr(method="spearman")["target"].drop("target")
    return c.sort_values(key=np.abs, ascending=False).rename("spearman_dengan_target").to_frame()


def fig_korelasi(ds):
    c = corr_table(ds)["spearman_dengan_target"].iloc[::-1]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(c.index, c.values, color=[AMBER if v < 0 else TEAL for v in c.values])
    ax.axvline(0, color="black", lw=0.8)
    ax.set(title="Korelasi (Spearman) fitur dengan energi 1 jam ke depan", xlabel="Koefisien korelasi")
    return fig


def fig_acf(df, max_hours=24):
    lags = np.arange(1, max_hours * 6 + 1)
    acf = [df["Appliances"].autocorr(l) for l in lags]
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.bar(lags / 6, acf, width=0.12, color=TEAL)
    ax.set(title="Autokorelasi turun cepat dan kembali sedikit naik pada lag 24 jam", xlabel="Selisih waktu (jam)",
           ylabel="Autokorelasi")
    return fig


def run():
    FIG_DIR.mkdir(parents=True, exist_ok=True); TAB_DIR.mkdir(parents=True, exist_ok=True)
    raw = load_raw()
    save_quality_report(raw)
    df = load_clean()
    ds = build_dataset(df)
    figs = {"eda_1_distribusi": fig_distribusi(df), "eda_2_tren_harian": fig_tren_harian(df),
            "eda_3_profil_jam": fig_profil_jam(df), "eda_4_heatmap_hari_jam": fig_heatmap(df),
            "eda_5_korelasi_fitur": fig_korelasi(ds), "eda_6_autokorelasi": fig_acf(df)}
    for name, f in figs.items():
        f.savefig(FIG_DIR / f"{name}.png"); plt.close(f)
    corr_table(ds).round(4).to_csv(TAB_DIR / "korelasi_fitur_target.csv")
    df[["Appliances", "lights", "T2", "RH_2", "T_out", "RH_out"]].describe().round(3).to_csv(TAB_DIR / "ringkasan_statistik.csv")
    print(corr_table(ds).round(3))
    print("acf lag 1 jam:", round(df['Appliances'].autocorr(6), 3), "lag 24 jam:", round(df['Appliances'].autocorr(144), 3))


if __name__ == "__main__":
    run()
