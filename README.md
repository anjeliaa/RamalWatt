# RamalWatt: perkiraan listrik rumah 1 jam ke depan

Proyek akhir Machine Learning (Informatika, Universitas Bengkulu). Tema **Energi**: memperkirakan pemakaian listrik alat rumah tangga untuk 1 jam ke depan, lalu menyajikannya sebagai kartu keputusan yang bisa dipahami pengguna awam.

![Antarmuka RamalWatt](docs/img/antarmuka.png)

## Ringkasan

| | |
|---|---|
| Masalah | Penghuni tidak tahu apakah satu jam ke depan akan padat atau lengang pemakaian listriknya |
| Data | [Appliances Energy Prediction](https://archive.ics.uci.edu/dataset/374/appliances+energy+prediction) (UCI), 19.735 pencatatan per 10 menit, satu rumah di Belgia, Januari-Mei 2016 |
| Target | Energi alat listrik (Wh) pada 1 jam ke depan |
| Model | Baseline rata-rata dan persistensi, dibandingkan dengan Ridge Regression dan Random Forest |
| Validasi | Pembagian kronologis 70/15/15 dengan jarak 1 jam; tuning dengan `TimeSeriesSplit` pada data latih saja |
| Kontribusi desain | Kartu keputusan: angka + rentang 80% + status terhadap jam yang sama + penjelasan per kelompok fitur + saran |
| Antarmuka | HTML/CSS/JavaScript biasa, dilayani Flask (tanpa Streamlit) |

## Hasil

Metrik pada data uji (bagian paling akhir secara waktu, tidak dipakai untuk memilih model). Satuan MAE dan RMSE: Wh per jam.

| Model | MAE | RMSE | R² |
|---|---:|---:|---:|
| Baseline rata-rata | 297,0 | 431,9 | -0,001 |
| Baseline persistensi | 195,0 | 377,1 | 0,237 |
| Ridge Regression | **177,3** | 314,2 | 0,470 |
| **Random Forest (dipilih)** | 179,5 | **308,0** | **0,491** |

- Random Forest dipilih berdasarkan MAE **validasi** terendah (188,9 vs 197,2 untuk Ridge). Pada data uji selisih MAE keduanya kecil (Ridge sedikit lebih rendah), sehingga keduanya setara untuk MAE; Random Forest unggul pada RMSE dan R².
- Rentang prediksi 80% mencakup 87,3% kasus uji (lebih lebar dari nominal karena galat validasi lebih besar daripada rata-rata).
- **Keterbatasan yang jujur:** R² di bawah 0,5. Model meremehkan lonjakan besar (bias sekitar -237 Wh pada kelompok beban tertinggi) dan lonjakan mendadak tidak dapat diperkirakan dari riwayat. Antarmuka menampilkan rentang ketidakpastian dan peringatan agar pengguna tidak terlalu percaya pada angka tunggal.

Ringkasan lengkap ada di notebook dan `reports/`.

## Cara menjalankan

Butuh Python 3.10 atau lebih baru.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m app.server               # lalu buka http://127.0.0.1:5000
```

Model terlatih sudah disertakan (`models/`), jadi aplikasi langsung berjalan. Berkas model dibuat dengan versi pustaka pada `requirements-lock.txt`; bila Anda mendapat peringatan versi scikit-learn, latih ulang dengan perintah berikut.

```bash
python -m src.pipeline             # EDA, pelatihan, analisis galat, contoh UI (sekitar 1 menit)
python -m src.pipeline --fast      # versi cepat dengan grid kecil

pip install -r requirements-dev.txt
pytest                             # 20 pengujian: fitur, prediktor, API
```

Bila `data/raw/energydata_complete.csv` hilang: `python scripts/download_data.py`.

## Struktur folder

```
.
├── README.md
├── LICENSE
├── requirements.txt            # dependensi aplikasi
├── requirements-dev.txt        # + pytest dan alat notebook
├── requirements-lock.txt       # versi persis saat model dilatih
├── app/                        # prototipe (Flask + HTML biasa)
│   ├── server.py               # endpoint: /, /api/info, /api/contoh, /api/prediksi
│   └── static/
│       ├── index.html
│       ├── css/style.css
│       ├── js/app.js
│       └── data/contoh_uji.json    # 9 skenario nyata dari data uji
├── data/
│   ├── README.md               # sumber, lisensi, deskripsi variabel
│   ├── raw/                    # dataset asli, tidak diubah
│   └── processed/              # fitur_target.csv (hasil rekayasa fitur)
├── src/                        # kode inti
│   ├── config.py               # path, konstanta, daftar fitur
│   ├── data.py                 # muat dan bersihkan, laporan kualitas
│   ├── features.py             # fitur, target, pembagian kronologis
│   ├── metrics.py              # metrik dan model baseline
│   ├── train.py                # tuning, seleksi, kalibrasi rentang, simpan model
│   ├── explain.py              # penjelasan prediksi per kelompok fitur
│   ├── predictor.py            # validasi input -> prediksi -> status -> saran
│   ├── eda.py                  # grafik eksplorasi
│   ├── error_analysis.py       # analisis kesalahan dan kepentingan fitur
│   ├── design_comparison.py    # perbandingan dua alternatif desain
│   ├── make_examples.py        # skenario uji untuk antarmuka
│   ├── plotstyle.py
│   └── pipeline.py             # menjalankan semuanya berurutan
├── notebooks/
│   ├── 01_eda_dan_preprocessing.ipynb
│   ├── 02_baseline_model_evaluasi.ipynb
│   └── 03_analisis_error_dan_kontribusi.ipynb
├── models/
│   ├── model_beban_listrik.joblib  # model + kalibrasi + referensi penjelasan
│   └── metadata.json               # metrik, parameter, tanggal pembagian data
├── reports/
│   ├── figures/                # 6 grafik EDA + 5 grafik analisis galat
│   └── tables/                 # metrik, tuning, galat, kepentingan fitur, dst.
├── tests/                      # pytest
├── scripts/download_data.py
└── docs/                       # tempat proposal, laporan, uji pengguna, presentasi
```

## Cara kerja singkat

1. **Fitur (12)** hanya memakai informasi pada waktu `t` atau sebelumnya: daya sekarang, rata-rata 1, 3, dan 24 jam, daya lampu, jam (sin/cos), akhir pekan, serta suhu dan kelembapan luar dan ruang tamu.
2. **Pembagian kronologis** (tanpa pengacakan) dengan jarak 6 langkah antar bagian. Standardisasi (Ridge) berada di dalam `Pipeline` sehingga parameternya dipelajari hanya dari data latih.
3. **Seleksi** model memakai MAE validasi; data uji hanya untuk laporan akhir.
4. **Rentang prediksi** diambil dari kuantil residual validasi per kelompok besar prediksi.
5. **Status** (rendah, normal, tinggi) membandingkan prediksi dengan sebaran target data latih pada jam dan jenis hari yang sama (persentil 25 dan 75).
6. **Penjelasan**: tiap kelompok fitur diganti nilai acak dari 64 baris data latih, lalu dilihat seberapa banyak prediksi berubah. Ini penjelasan lokal yang bersifat perkiraan, bukan bukti sebab-akibat.

## API

| Metode | Jalur | Fungsi |
|---|---|---|
| GET | `/api/info` | Info model, metrik uji, rentang data latih |
| GET | `/api/contoh` | Skenario dari data uji beserta nilai aktual |
| POST | `/api/prediksi` | Prediksi; galat validasi dikembalikan dengan status 400 |

Contoh isi permintaan `POST /api/prediksi` (daya dalam watt, waktu format ISO):

```json
{"waktu": "2016-05-20T19:00", "daya_sekarang_w": 600, "daya_1jam_w": 900, "daya_3jam_w": 700,
 "daya_24jam_w": 580, "lampu_1jam_w": 30, "suhu_luar_c": 12, "rh_luar": 70,
 "suhu_dalam_c": 21, "rh_dalam": 40}
```

## Keterbatasan

- Satu rumah di Belgia selama 137 hari; belum mencakup musim lain dan belum tentu cocok untuk rumah di Indonesia.
- Data latih lebih dingin daripada data uji; antarmuka memperingatkan bila input di luar rentang data latih.
- Bukan alat ukur resmi dan bukan sertifikasi apa pun.
- Saran bersifat aturan sederhana dan belum divalidasi pada pengguna.

## Dokumen proyek

Proposal, laporan, catatan uji pengguna, logbook, dan presentasi dikerjakan terpisah (lihat `docs/README.md`). Catatan desain teknis ada di `docs/catatan_desain.md`. Pernyataan penggunaan AI ada di `docs/penggunaan_ai.md` dan perlu dilengkapi kelompok.