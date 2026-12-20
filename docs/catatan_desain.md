# Catatan desain

Catatan teknis singkat sebagai bahan proposal dan laporan. Angka diambil dari `models/metadata.json` dan `reports/tables/`.

## Masalah dan pengguna
Penghuni rumah tidak tahu apakah satu jam ke depan akan padat atau lengang pemakaian listriknya, sehingga sulit memutuskan kapan menunda atau menjalankan alat berdaya besar. Solusi umum (tagihan bulanan atau grafik riwayat) hanya melihat ke belakang.

**Target prediksi:** energi alat listrik (Wh) selama 1 jam ke depan.

## Asumsi awal dan bukti (notebook 01)
| Asumsi | Bukti dari data | Kesimpulan |
|---|---|---|
| A1. Suhu luar penentu utama pemakaian | Korelasi Spearman suhu luar dengan target sekitar 0,22; pemakaian terkini sekitar 0,75 | Dibantah sebagian |
| A2. Pemakaian 1 jam terakhir cukup untuk menebak jam depan | Baseline persistensi: R² uji sekitar 0,24; autokorelasi lag 1 jam sekitar 0,32 | Didukung sebagian, tidak cukup |
| A3. Lonjakan dapat diperkirakan dari riwayat | Kasus galat terbesar adalah lonjakan mendadak setelah pemakaian rendah (notebook 03) | Dibantah untuk lonjakan mendadak |

## Dua alternatif rancangan
- **A. Regresi angka, status diturunkan.** Model memberi Wh/jam, rentang ketidakpastian, dan status (rendah/normal/tinggi) dibandingkan jam yang sama pada data latih.
- **B. Klasifikasi langsung** tiga kelas beban.

Perbandingan pada data uji (`reports/tables/perbandingan_desain.csv`): F1 makro sama-sama sekitar 0,59; akurasi B sedikit lebih tinggi (0,79 vs 0,75). **Dipilih A** karena hanya A yang memberi angka, rentang, dan penjelasan untuk pengambilan keputusan, dengan kehilangan akurasi kelas yang kecil.

## Kontribusi desain (satu kontribusi orisinal, ditulis ringkas)
**Kartu keputusan dengan penjelasan per kelompok fitur.** Satu prediksi disajikan sebagai:
1. angka dan rentang 80% (dikalibrasi dari residual validasi per kelompok besar prediksi),
2. status relatif terhadap jam dan jenis hari yang sama,
3. pengaruh tiap kelompok fitur (marginalisasi terhadap 64 baris referensi data latih),
4. saran berbasis aturan sederhana, dan
5. peringatan bila input di luar rentang data latih.

Kontribusi ini bukan algoritma baru: ia menggabungkan teknik yang sudah ada menjadi rancangan interaksi untuk kebutuhan pengguna rumah tangga. Klaim orisinalitas sebaiknya dinyatakan secara terbatas seperti ini di laporan.

## Ukuran efektivitas yang bisa dipakai pada uji pengguna
`app/static/data/contoh_uji.json` berisi 9 skenario nyata dari data uji beserta nilai aktualnya. Contoh ukuran sederhana:
- **Ketepatan keputusan:** pengguna diminta memutuskan "tunda alat berdaya besar" atau "lanjut" untuk tiap skenario, lalu dibandingkan dengan beban aktual (tinggi atau tidak).
- **Waktu penyelesaian tugas** dengan dan tanpa kartu keputusan.
- **Pemahaman:** apakah pengguna dapat menjelaskan alasan perkiraan dari bagian penjelasan.

Sampel 2 pengguna terlalu kecil untuk menyimpulkan dampak luas; laporkan sebagai temuan awal.

## Keterbatasan yang perlu dinyatakan
- Satu rumah di Belgia, 137 hari (Januari sampai Mei 2016): belum mencakup musim panas atau gugur, dan belum tentu cocok untuk rumah di Indonesia.
- Data latih lebih dingin daripada data uji; pergeseran musim membuat generalisasi lebih berat.
- Model meremehkan lonjakan besar (bias sekitar -237 Wh pada kelompok beban tertinggi) dan rentang prediksi kurang mencakup lonjakan (sekitar 65% pada kelompok tersebut).
- R² uji sekitar 0,49: model berguna sebagai penunjang keputusan kasar, bukan pengukur.
- Penjelasan per kelompok bersifat korelatif, bukan sebab-akibat.
- Saran berbasis aturan sederhana dan belum divalidasi pada pengguna.
