#!/usr/bin/env python3
"""Графики раздела о выборе структуры: ``structure-bic.pdf`` и ``structure-kde.pdf``.

Выборка та же, что в ``initializers_plots.py``. Нужна ветка ``iraedeus/structure-selection-module``
репозитория ``pysatl-mpest``. Запуск из окружения библиотеки: ``python figures/structure_plots.py``.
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
from pysatl_mpest.estimators import EM
from pysatl_mpest.estimators.iterative import StepBreakpointer
from pysatl_mpest.information_criteria import BIC
from pysatl_mpest.initializers import ClusterInitializer, KMeansPartitioner, MultiStartRefiningInitializer
from pysatl_mpest.kde import SheatherJonesSelector, SilvermanSelector, gaussian_kde_density
from pysatl_mpest.optimizers import ScipyNelderMead
from pysatl_mpest.structure_selection import CriterionStructureSelector, KDEPeaksCountSelector

OUT = Path(__file__).resolve().parent
NORMAL = ParametricFamilyRegister.get(FamilyName.NORMAL)
EXPONENTIAL = ParametricFamilyRegister.get(FamilyName.EXPONENTIAL)

for path in font_manager.findSystemFonts():
    if Path(path).name in {"cmunrm.otf", "cmunrm.ttf"}:
        font_manager.fontManager.addfont(path)
plt.rcParams.update(
    {"font.family": "serif", "font.serif": ["CMU Serif", "DejaVu Serif"], "font.size": 11, "axes.unicode_minus": False}
)


def sample():
    rng = np.random.default_rng(42)
    return np.concatenate([rng.normal(-8, 1, 200), rng.normal(-3, 0.7, 200), rng.exponential(2, 300)])


def save(fig, name):
    fig.tight_layout()
    fig.savefig(OUT / name, metadata={"CreationDate": None})
    plt.close(fig)


def bic(X):
    """Лучший BIC при каждом K: только нормальные компоненты и наборы с экспоненциальными."""

    em = EM(breakpointers=[StepBreakpointer(100)], pruners=[], optimizer=ScipyNelderMead())
    initializer = MultiStartRefiningInitializer(ClusterInitializer(KMeansPartitioner()), em, n_init=10)
    selector = CriterionStructureSelector(BIC(), {NORMAL, EXPONENTIAL}, 5, initializer)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ranking = selector.rank(X, random_state=42)
    for c in ranking.candidates:
        print(c.k, [family.name for family in c.families], round(c.score, 1))

    fig, ax = plt.subplots(figsize=(7, 3))
    best = ranking.best
    for label, mixed, marker, face in [
        ("только нормальные", False, "o", "white"),
        ("с экспоненциальными", True, "s", "black"),
    ]:
        scores = {}
        for c in ranking.candidates:
            if (EXPONENTIAL in c.families) == mixed:
                scores.setdefault(c.k, c.score)
        sizes = sorted(scores)
        values = [scores[k] for k in sizes]
        ax.plot(sizes, values, color="black", linewidth=0.8, marker=marker, markerfacecolor=face, label=label)
    ax.annotate("выбран", (best.k, best.score), textcoords="offset points", xytext=(0, -15), ha="center")
    ax.set(xlabel="число компонент", ylabel="BIC", xticks=range(1, 6))
    ax.margins(y=0.18)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False)
    save(fig, "structure-bic.pdf")


def kde(X):
    """Ядерная оценка и её пики при двух правилах ширины окна."""

    fig, axes = plt.subplots(1, 2, figsize=(8, 3), sharey=True)
    rules = [("Правило Сильвермана", SilvermanSelector()), ("Правило Шизера–Джонса", SheatherJonesSelector())]
    for ax, (title, rule) in zip(axes, rules):
        h = rule.select(X)
        k = KDEPeaksCountSelector(rule, max_components=50).select(X).k
        grid = np.linspace(X.min() - 3 * h, X.max() + 3 * h, 1024)
        density = gaussian_kde_density(X, h, grid)
        peaks = np.flatnonzero((density[1:-1] > density[:-2]) & (density[1:-1] > density[2:])) + 1
        assert len(peaks) == k
        print(title, round(h, 3), k, np.round(grid[peaks], 2))
        ax.hist(X, bins=70, density=True, color="#d9d9d9", edgecolor="#bfbfbf", linewidth=0.5)
        ax.plot(grid, density, color="black", linewidth=1.4)
        ax.plot(grid[peaks], density[peaks], "v", color="black", markersize=6)
        ax.set(title=title, xlabel="x")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("плотность")
    save(fig, "structure-kde.pdf")


if __name__ == "__main__":
    X = sample()
    bic(X)
    kde(X)
