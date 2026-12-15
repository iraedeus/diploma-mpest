#!/usr/bin/env python3
"""Графики раздела об инициализации: ``initializers-starts.pdf`` и ``initializers-runs.pdf``.

Выборки, зерна и настройки совпадают с ``docs/tools/make_figures.py`` репозитория ``pysatl-mpest``.
Запуск из окружения библиотеки: ``python figures/initializers_plots.py``.
"""

import warnings
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager
from pysatl_core.families import ParametricFamilyRegister
from pysatl_core.types import FamilyName
from pysatl_mpest.core import MixtureModel
from pysatl_mpest.estimators import EM
from pysatl_mpest.estimators.iterative import StepBreakpointer
from pysatl_mpest.initializers import (
    ClusterInitializer,
    InitializationError,
    KMeansPartitioner,
    QuantilePartitioner,
    RandomCentersPartitioner,
    RefiningInitializer,
)
from pysatl_mpest.optimizers import ScipyNelderMead

OUT = Path(__file__).resolve().parent
NORMAL = ParametricFamilyRegister.get(FamilyName.NORMAL)
EXPONENTIAL = ParametricFamilyRegister.get(FamilyName.EXPONENTIAL)
N_INIT = 10

for path in font_manager.findSystemFonts():
    if Path(path).name in {"cmunrm.otf", "cmunrm.ttf"}:
        font_manager.fontManager.addfont(path)
plt.rcParams.update({"font.family": "serif", "font.serif": ["CMU Serif", "DejaVu Serif"], "font.size": 11, "axes.unicode_minus": False})


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, metadata={"CreationDate": None})
    plt.close(fig)


def starts():
    """Старты по двум способам разбиения одной выборки."""

    rng = np.random.default_rng(42)
    X = np.concatenate([rng.normal(-8, 1, 200), rng.normal(-3, 0.7, 200), rng.exponential(2, 300)])
    grid = np.linspace(-13, 14, 600)
    fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
    for ax, title, partitioner in zip(
        axes, ["k-средних", "Квантильные отрезки"], [KMeansPartitioner(), QuantilePartitioner()]
    ):
        start = ClusterInitializer(partitioner).initialize(X, [NORMAL, NORMAL, EXPONENTIAL], random_state=42)
        ax.hist(X, bins=70, density=True, color="#d9d9d9", edgecolor="#bfbfbf", linewidth=0.5)
        for weight, component in zip(start.weights, start):
            style = ":" if component.family_name == "Normal" else "-."
            ax.plot(grid, weight * MixtureModel([component]).pdf(grid), color="#555555", linewidth=1, linestyle=style)
        ax.plot(grid, start.pdf(grid), color="black", linewidth=1.6)
        ax.set(title=title, xlabel="x", xlim=(grid[0], grid[-1]))
        ax.spines[["top", "right"]].set_visible(False)
        print(title, round(start.loglikelihood(X), 1), [(round(w, 3), c.parameters) for w, c in zip(start.weights, start)])
    axes[0].set_ylabel("плотность")
    save(fig, "initializers-starts.pdf")


def scores(initializer, X, families):
    """Правдоподобие каждого запуска: запуск i мультистарта получает i-го потомка генератора."""

    result = []
    for child in np.random.default_rng(0).spawn(N_INIT):
        try:
            result.append(initializer.initialize(X, families, random_state=child).loglikelihood(X))
        except InitializationError:
            result.append(np.nan)
    return result


def runs():
    """Запуски мультистарта: по старту и после 20 итераций EM."""

    truth = MixtureModel([NORMAL(mu=m, sigma=1) for m in [-20, -14, -4, 0, 9, 20]])
    X = truth.generate(size=900, random_state=3)
    start = ClusterInitializer(RandomCentersPartitioner())
    em = EM(breakpointers=[StepBreakpointer(20)], pruners=[], optimizer=ScipyNelderMead())
    fig, ax = plt.subplots(figsize=(8, 3.2))
    series = [("старт", start, "o", "white", -15), ("после 20 итераций EM", RefiningInitializer(start, em), "s", "black", 8)]
    for label, initializer, marker, face, offset in series:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            values = scores(initializer, X, [NORMAL] * 6)
        print(label, np.round(values, 1))
        best = int(np.nanargmax(values))
        numbers = np.arange(1, N_INIT + 1)
        ax.plot(numbers, values, color="black", linestyle="none", marker=marker, markerfacecolor=face, label=label)
        ax.annotate("лучший", (numbers[best], values[best]), textcoords="offset points", xytext=(0, offset), ha="center")
    ax.set(xlabel="номер запуска", ylabel="логарифм правдоподобия", xticks=numbers)
    ax.margins(y=0.17)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
    save(fig, "initializers-runs.pdf")


if __name__ == "__main__":
    starts()
    runs()
