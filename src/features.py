"""Rekayasa fitur dan pemisahan data kronologis.

Masalah: pada waktu t, perkirakan ENERGI alat listrik (Wh) selama 1 jam berikutnya,
yaitu jumlah Appliances pada t+10 menit ... t+60 menit.
Semua fitur hanya memakai informasi pada waktu <= t (tanpa kebocoran masa depan).
"""
import numpy as np
import pandas as pd

from .config import FEATURES, GAP, HORIZON, TRAIN_FRAC, VAL_FRAC

W1H, W3H, W24H = 6, 18, 144  # jendela rata-rata dalam jumlah langkah 10 menit


def time_features(hour_float, weekday):
    """Fitur waktu siklik. hour_float = jam + menit/60; weekday: Senin=0 ... Minggu=6."""
    ang = 2 * np.pi * np.asarray(hour_float, dtype=float) / 24.0
    return np.sin(ang), np.cos(ang), (np.asarray(weekday) >= 5).astype(int)


def build_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Bangun tabel fitur + target dari data bersih (indeks waktu, interval 10 menit)."""
    app, lights = df["Appliances"], df["lights"]
    f = pd.DataFrame(index=df.index)
    f["app_now"] = app
    f["app_mean_1h"] = app.rolling(W1H).mean()
    f["app_mean_3h"] = app.rolling(W3H).mean()
    f["app_mean_24h"] = app.rolling(W24H).mean()
    f["lights_mean_1h"] = lights.rolling(W1H).mean()
    hour = df.index.hour + df.index.minute / 60.0
    s, c, wk = time_features(hour, df.index.dayofweek)
    f["hour_sin"], f["hour_cos"], f["is_weekend"] = s, c, wk
    f["T_out"], f["RH_out"] = df["T_out"], df["RH_out"]
    f["T_in"], f["RH_in"] = df["T2"], df["RH_2"]  # T2/RH_2 = ruang tamu
    # target: jumlah konsumsi t+1 ... t+6
    f["target"] = app.shift(-HORIZON).rolling(HORIZON).sum()
    f["hour"] = df.index.hour  # untuk analisis & status per jam (bukan fitur model)
    return f.dropna()


def chronological_split(n: int, train_frac=TRAIN_FRAC, val_frac=VAL_FRAC, gap=GAP):
    """Indeks posisi train/val/test berurutan waktu, dengan jarak pemisah (gap)."""
    n_train = int(n * train_frac)
    n_val = int(n * val_frac)
    tr = np.arange(0, n_train)
    va = np.arange(n_train + gap, n_train + gap + n_val)
    te = np.arange(n_train + gap + n_val + gap, n)
    return tr, va, te


def get_xy(ds: pd.DataFrame):
    return ds[FEATURES], ds["target"]
