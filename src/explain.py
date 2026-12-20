"""Penjelasan prediksi per kelompok fitur (kontribusi orisinal proyek).

Pengaruh kelompok g = prediksi(x) - rata-rata prediksi(x dengan kelompok g diganti baris acak data latih).
Artinya: seberapa banyak perkiraan berubah dibanding bila kelompok itu "tidak diketahui / rata-rata".
Ini penjelasan lokal bergaya marginalisasi; nilainya tidak harus berjumlah tepat sama dengan prediksi
karena model tidak linear (ada interaksi antar-kelompok).
"""
import numpy as np


def group_contributions(model, x_row, ref_rows, features, groups):
    """Kembalikan dict {kelompok: pengaruh_Wh}. x_row: array (n_fitur,), ref_rows: array (m, n_fitur)."""
    x_row = np.asarray(x_row, dtype=float).reshape(1, -1)
    base = float(model.predict(_wrap(x_row, features))[0])
    out = {}
    for g, cols in groups.items():
        idx = [features.index(c) for c in cols]
        X_rep = np.tile(x_row, (len(ref_rows), 1))
        X_rep[:, idx] = ref_rows[:, idx]
        out[g] = base - float(np.mean(model.predict(_wrap(X_rep, features))))
    return base, out


def _wrap(arr, features):
    """Bungkus array menjadi DataFrame bernama kolom agar kompatibel dengan Pipeline/Forest yang dilatih dari DataFrame."""
    import pandas as pd
    return pd.DataFrame(arr, columns=features)
