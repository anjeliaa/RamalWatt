"""Pemuatan dan pembersihan data mentah."""
import json
import pandas as pd

from .config import DATA_RAW, RAW_DROP, TAB_DIR


def load_raw(path=DATA_RAW) -> pd.DataFrame:
    """Baca CSV mentah. Beberapa angka pada berkas asli berisi spasi di depan; pandas menanganinya."""
    df = pd.read_csv(path, parse_dates=["date"])
    return df


def clean(df: pd.DataFrame) -> pd.DataFrame:
    """Pembersihan minimal yang dapat dipertanggungjawabkan.

    - membuang rv1 & rv2 (dua variabel acak bawaan dataset, tidak punya makna fisik)
    - mengurutkan berdasarkan waktu dan menjadikan waktu sebagai indeks
    - memastikan interval 10 menit seragam (tidak ada celah)
    Lonjakan konsumsi TIDAK dibuang: itu perilaku nyata yang justru ingin diprediksi.
    """
    out = df.drop(columns=[c for c in RAW_DROP if c in df.columns]).copy()
    out = out.sort_values("date").drop_duplicates(subset="date").set_index("date")
    diffs = out.index.to_series().diff().dropna().unique()
    if len(diffs) != 1 or diffs[0] != pd.Timedelta(minutes=10):
        raise ValueError(f"Interval waktu tidak seragam: {diffs}")
    return out


def load_clean() -> pd.DataFrame:
    return clean(load_raw())


def quality_report(df_raw: pd.DataFrame) -> dict:
    """Ringkasan kualitas data untuk dokumentasi."""
    df = df_raw.set_index("date")
    q1, q3 = df["Appliances"].quantile([0.25, 0.75])
    iqr = q3 - q1
    upper = q3 + 1.5 * iqr
    report = {
        "jumlah_baris": int(len(df)),
        "jumlah_kolom": int(df.shape[1]),
        "rentang_waktu": [str(df.index.min()), str(df.index.max())],
        "jumlah_hari": round((df.index.max() - df.index.min()).total_seconds() / 86400, 1),
        "nilai_hilang_total": int(df.isna().sum().sum()),
        "baris_duplikat": int(df.index.duplicated().sum()),
        "interval_unik": [str(x) for x in df.index.to_series().diff().dropna().unique()],
        "appliances_batas_atas_iqr": float(upper),
        "appliances_pencilan_iqr": int((df["Appliances"] > upper).sum()),
        "appliances_pencilan_persen": round(float((df["Appliances"] > upper).mean() * 100), 2),
        "catatan": "Pencilan dipertahankan karena merupakan lonjakan pemakaian yang nyata.",
    }
    return report


def save_quality_report(df_raw: pd.DataFrame):
    TAB_DIR.mkdir(parents=True, exist_ok=True)
    rep = quality_report(df_raw)
    (TAB_DIR / "kualitas_data.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False))
    return rep
