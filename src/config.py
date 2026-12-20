"""Konfigurasi terpusat: path, konstanta eksperimen, dan daftar fitur."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw" / "energydata_complete.csv"
DATA_PROCESSED = ROOT / "data" / "processed" / "fitur_target.csv"
MODELS_DIR = ROOT / "models"
BUNDLE_PATH = MODELS_DIR / "model_beban_listrik.joblib"
METADATA_PATH = MODELS_DIR / "metadata.json"
FIG_DIR = ROOT / "reports" / "figures"
TAB_DIR = ROOT / "reports" / "tables"
EXAMPLES_PATH = ROOT / "app" / "static" / "data" / "contoh_uji.json"

SEED = 42
STEPS_PER_HOUR = 6          # data dicatat tiap 10 menit
HORIZON = 6                 # prediksi 6 langkah = 1 jam ke depan
TRAIN_FRAC = 0.70
VAL_FRAC = 0.15
GAP = HORIZON               # jarak pemisah antar-bagian agar jendela target tidak tumpang tindih
INTERVAL_LEVEL = 0.80       # rentang prediksi 80% (kuantil 10% - 90%)

# Fitur yang bisa diisi pengguna (12 fitur)
FEATURES = [
    "app_now", "app_mean_1h", "app_mean_3h", "app_mean_24h",
    "lights_mean_1h",
    "hour_sin", "hour_cos", "is_weekend",
    "T_out", "RH_out",
    "T_in", "RH_in",
]

# Pengelompokan fitur untuk penjelasan prediksi
FEATURE_GROUPS = {
    "pemakaian_terkini": ["app_now", "app_mean_1h"],
    "pola_jam_hari": ["app_mean_3h", "app_mean_24h"],
    "lampu": ["lights_mean_1h"],
    "waktu": ["hour_sin", "hour_cos", "is_weekend"],
    "cuaca_luar": ["T_out", "RH_out"],
    "ruang_tamu": ["T_in", "RH_in"],
}

GROUP_LABELS = {
    "pemakaian_terkini": "Pemakaian listrik saat ini",
    "pola_jam_hari": "Pola 3 jam & 24 jam terakhir",
    "lampu": "Pemakaian lampu",
    "waktu": "Jam dan jenis hari",
    "cuaca_luar": "Cuaca di luar rumah",
    "ruang_tamu": "Kondisi ruang tamu",
}

# Nama kolom mentah pada dataset -> peran
RAW_DROP = ["rv1", "rv2"]  # variabel acak bawaan dataset (pembanding), bukan sinyal
