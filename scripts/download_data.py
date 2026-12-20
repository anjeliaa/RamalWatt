"""Unduh ulang dataset mentah bila berkas data/raw/energydata_complete.csv hilang.

Sumber asli: UCI Machine Learning Repository, "Appliances Energy Prediction" (Candanedo et al., 2017).
Skrip ini memakai salinan di GitHub; Anda juga bisa mengunduh dari halaman UCI lalu menaruhnya di data/raw/.
"""
import sys
import urllib.request
from pathlib import Path

URL = "https://raw.githubusercontent.com/LuisM78/Appliances-energy-prediction-data/master/energydata_complete.csv"
DEST = Path(__file__).resolve().parents[1] / "data" / "raw" / "energydata_complete.csv"


def main(force=False):
    if DEST.exists() and not force:
        print(f"Sudah ada: {DEST} (pakai --force untuk mengunduh ulang)")
        return
    DEST.parent.mkdir(parents=True, exist_ok=True)
    print(f"Mengunduh {URL} ...")
    urllib.request.urlretrieve(URL, DEST)
    print(f"Tersimpan: {DEST} ({DEST.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main(force="--force" in sys.argv)
