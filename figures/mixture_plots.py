#!/usr/bin/env python3
"""График подраздела о модели смеси: ``mixture-example.pdf``.

Выборка та же, что в ``initializers_plots.py`` и ``structure_plots.py``. Нужны только NumPy и Matplotlib.
Запуск: ``python figures/mixture_plots.py``.
"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager

OUT = Path(__file__).resolve().parent

for path in font_manager.findSystemFonts():
    if Path(path).name in {"cmunrm.otf", "cmunrm.ttf"}:
        font_manager.fontManager.addfont(path)
plt.rcParams.update(
    {
        "font.family": "serif",
        "font.serif": ["CMU Serif", "DejaVu Serif"],
        "font.size": 11,
        "mathtext.fontset": "cm",
        "axes.unicode_minus": False,
        "hatch.linewidth": 0.5,
    }
)


def normal(x, mean, std):
    return np.exp(-0.5 * ((x - mean) / std) ** 2) / (std * np.sqrt(2 * np.pi))


def exponential(x, mean):
    return np.where(x >= 0, np.exp(-np.clip(x, 0, None) / mean) / mean, 0.0)


def example():
    """Гистограмма выборки, взвешенные плотности трёх компонент и плотность смеси."""

    rng = np.random.default_rng(42)
    X = np.concatenate([rng.normal(-8, 1, 200), rng.normal(-3, 0.7, 200), rng.exponential(2, 300)])

    x = np.linspace(-12, 16, 4001)
    parts = [2 / 7 * normal(x, -8, 1), 2 / 7 * normal(x, -3, 0.7), 3 / 7 * exponential(x, 2)]

    fig, ax = plt.subplots(figsize=(7, 3))
    ax.hist(X, bins=70, density=True, color="#d9d9d9", edgecolor="#bfbfbf", linewidth=0.5, label="выборка")
    labels = [(-8, 0.126), (-1.5, 0.15), (2.1, 0.16)]
    for j, (part, hatch, place) in enumerate(zip(parts, ["///", "...", "\\\\\\"], labels), start=1):
        ax.fill_between(x, part, facecolor="none", edgecolor="#707070", hatch=hatch, linewidth=0)
        ax.text(*place, rf"$\omega_{j} f_{j}$", ha="center", fontsize=13)
    ax.plot(x, sum(parts), color="black", linewidth=1.3, label="плотность смеси")
    ax.set(xlabel="x", ylabel="плотность", xlim=(-12, 16), ylim=(0, 0.225))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper right")
    fig.tight_layout()
    fig.savefig(OUT / "mixture-example.pdf", metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    example()
