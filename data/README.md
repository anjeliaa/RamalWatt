# Data

## Sumber
**Appliances Energy Prediction** (UCI Machine Learning Repository).
Candanedo, L. M., Feldheim, V., & Deramaix, D. (2017). *Data driven prediction models of energy use of
appliances in a low-energy house.* Energy and Buildings, 140, 81-97.
Lisensi dan ketentuan terkini: lihat halaman dataset di UCI (dilaporkan CC BY 4.0).

Berkas `raw/energydata_complete.csv` adalah salinan tanpa perubahan. Bila hilang:
`python scripts/download_data.py`.

## Isi
- 19.735 baris, interval **10 menit**, 11 Januari 2016 17:00 sampai 27 Mei 2016 18:00 (sekitar 137 hari).
- Satu rumah berenergi rendah di Belgia. Tidak ada nilai hilang dan tidak ada celah waktu.
- Tidak berisi data pribadi yang dapat mengidentifikasi individu.

| Kolom | Arti |
|---|---|
| `date` | Waktu pencatatan |
| `Appliances` | Energi alat listrik (Wh per 10 menit) |
| `lights` | Energi lampu (Wh per 10 menit) |
| `T1`-`T9`, `RH_1`-`RH_9` | Suhu (°C) dan kelembapan (%) di dalam rumah: T1 dapur, T2 ruang tamu, T3 laundry, T4 ruang kerja, T5 kamar mandi, T6 luar (utara), T7 setrika, T8 kamar remaja, T9 kamar orang tua |
| `T_out`, `RH_out` | Suhu dan kelembapan luar dari stasiun cuaca terdekat |
| `Press_mm_hg`, `Windspeed`, `Visibility`, `Tdewpoint` | Tekanan, kecepatan angin, jarak pandang, titik embun |
| `rv1`, `rv2` | Dua variabel acak bawaan dataset (dibuang) |

## Berkas turunan (`processed/`)
`fitur_target.csv` dihasilkan oleh `python -m src.train`: 12 fitur, target, dan jam. Fitur memakai informasi pada
waktu `t` atau sebelumnya. Target adalah jumlah `Appliances` pada `t+10` sampai `t+60` menit (Wh dalam 1 jam ke depan).
Baris awal (kurang dari 24 jam riwayat) dan akhir (kurang dari 1 jam masa depan) dibuang.
