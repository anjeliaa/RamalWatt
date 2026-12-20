"""Jalankan seluruh alur: EDA -> pelatihan -> analisis galat -> perbandingan desain -> contoh untuk UI.

    python -m src.pipeline          # penuh (sekitar 1-2 menit)
    python -m src.pipeline --fast   # grid lebih kecil untuk uji cepat
"""
import sys

from . import design_comparison, eda, error_analysis, make_examples, train


def main(fast: bool = False):
    print("== 1/5 EDA"); eda.run()
    print("== 2/5 Pelatihan & evaluasi"); train.run(fast=fast)
    print("== 3/5 Analisis galat"); error_analysis.run()
    print("== 4/5 Perbandingan desain"); design_comparison.run()
    print("== 5/5 Contoh data uji untuk UI"); make_examples.run()
    print("Selesai. Jalankan aplikasi dengan:  python -m app.server")


if __name__ == "__main__":
    main(fast="--fast" in sys.argv)
