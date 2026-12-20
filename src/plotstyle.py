"""Gaya grafik seragam untuk seluruh laporan."""
import sys

import matplotlib
if "ipykernel" not in sys.modules:   # skrip/CLI: tanpa jendela; notebook: biarkan backend inline
    matplotlib.use("Agg")
import matplotlib.pyplot as plt

TEAL, AMBER, BLUE, GREY, INK = "#1F5F5B", "#C98A1B", "#2F6DA3", "#7C8B88", "#19282D"


def apply():
    plt.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 150, "savefig.bbox": "tight",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
        "text.color": INK, "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left",
        "axes.grid": True, "grid.color": "#D5DDDA", "grid.linewidth": 0.7, "axes.axisbelow": True,
        "font.size": 10, "legend.frameon": False,
    })


apply()
