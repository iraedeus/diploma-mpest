#!/usr/bin/env python3
"""Графики для слайдов о выборе структуры: ``talk-fit-*.pdf``, ``talk-pair-*.pdf``, ``talk-bic.pdf`` и ``talk-peaks.pdf``.

Выборка и настройки те же, что в ``figures/structure_plots.py``. Нужна ветка ``iraedeus/structure-selection-module``
репозитория ``pysatl-mpest``. Запуск из окружения библиотеки: ``python seminar/figures/talk_structure_plots.py``.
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
# Структуры на слайде: (число нормальных, число экспоненциальных) компонент
SHOWN = {(3, 0): "nnn", (2, 1): "nne", (3, 1): "nnne"}

for path in font_manager.findSystemFonts():
    if Path(path).name == "cmunss.otf":
        font_manager.fontManager.addfont(path)
plt.rcParams.update(
    {"font.family": "CMU Sans Serif", "font.size": 10, "font.weight": 500, "axes.labelweight": 500, "axes.unicode_minus": True}
)


def structure(candidate):
    normal = sum(family == NORMAL for family in candidate.families)
    return normal, candidate.k - normal


def fits(X, candidates):
    """Оценённые смеси трёх структур и слагаемые BIC."""

    grid = np.linspace(-12, 12, 1201)
    for candidate in candidates:
        fit = -2 * candidate.mixture.loglikelihood(X)
        print(structure(candidate), "-2lnL", round(fit, 1), "штраф", round(candidate.score - fit, 1), "BIC", round(candidate.score, 1))
        name = SHOWN.get(structure(candidate))
        if name is None:
            continue
        for kind, size in [("fit", (1.85, 0.53)), ("pair", (2.55, 0.85))]:
            draw(X, candidate.mixture, grid, size, f"talk-{kind}-{name}.pdf")


def draw(X, mixture, grid, size, name):
    """Плотность смеси поверх гистограммы выборки."""

    fig, ax = plt.subplots(figsize=size)
    ax.hist(X, bins=np.linspace(-12, 12, 61), weights=np.full(len(X), 1 / len(X) / 0.4), color="#dcdcdc")
    ax.plot(grid, mixture.pdf(grid), color="black", linewidth=1)
    ax.set(xlim=(-12, 12), ylim=(0, 0.23), xticks=[], yticks=[])
    ax.spines[["top", "right", "left"]].set_visible(False)
    fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.03)
    fig.savefig(OUT / name, metadata={"CreationDate": None})
    plt.close(fig)


def bic(candidates, best):
    """Лучший BIC при каждом числе компонент."""

    fig, ax = plt.subplots(figsize=(5.2, 2.15))
    for mixed, marker, face in [(False, "o", "white"), (True, "s", "black")]:
        scores = {}
        for candidate in candidates:
            if (structure(candidate)[1] > 0) == mixed:
                scores.setdefault(candidate.k, candidate.score)
        sizes = sorted(scores)
        ax.plot(sizes, [scores[k] for k in sizes], color="black", linewidth=0.9, marker=marker, markerfacecolor=face)
    ax.plot(best.k, best.score, "o", markersize=13, markerfacecolor="none", color="black")
    ax.text(3.15, 3800, "только нормальные")
    ax.text(3.7, 3490, "с экспоненциальными")
    ax.text(2.85, 3490, "выбрана", ha="right", fontfamily="CMU Sans Serif")
    ax.set(xlabel="число компонент", ylabel="BIC", xticks=range(1, 6), ylim=(3450, 4180), yticks=[3600, 3800, 4000])
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "talk-bic.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def peaks(X):
    """Пики ядерной оценки плотности при двух правилах ширины окна."""

    fig, axes = plt.subplots(1, 2, figsize=(5.6, 2.0), sharey=True)
    rules = [("правило Сильвермана", SilvermanSelector()), ("правило Шизера–Джонса", SheatherJonesSelector())]
    for ax, (title, rule) in zip(axes, rules):
        h = rule.select(X)
        k = KDEPeaksCountSelector(rule, max_components=50).select(X).k
        grid = np.linspace(X.min() - 3 * h, X.max() + 3 * h, 1024)
        density = gaussian_kde_density(X, h, grid)
        tops = np.flatnonzero((density[1:-1] > density[:-2]) & (density[1:-1] > density[2:])) + 1
        assert len(tops) == k
        print(title, "пиков", k)
        ax.hist(X, bins=70, density=True, color="#dcdcdc")
        ax.plot(grid, density, color="black", linewidth=1)
        ax.plot(grid[tops], density[tops], "v", color="black", markersize=5)
        ax.set_title(f"{title}, пиков: {k}", fontsize=10, fontweight=500)
        ax.set(yticks=[], xticks=[-10, 0, 10])
        ax.spines[["top", "right", "left"]].set_visible(False)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "talk-peaks.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def main():
    rng = np.random.default_rng(42)
    X = np.concatenate([rng.normal(-8, 1, 200), rng.normal(-3, 0.7, 200), rng.exponential(2, 300)])
    em = EM(breakpointers=[StepBreakpointer(100)], pruners=[], optimizer=ScipyNelderMead())
    initializer = MultiStartRefiningInitializer(ClusterInitializer(KMeansPartitioner()), em, n_init=10)
    selector = CriterionStructureSelector(BIC(), {NORMAL, EXPONENTIAL}, 5, initializer)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        ranking = selector.rank(X, random_state=42)
    fits(X, ranking.candidates)
    bic(ranking.candidates, ranking.best)
    peaks(X)


if __name__ == "__main__":
    main()
