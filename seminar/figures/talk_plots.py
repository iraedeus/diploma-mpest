#!/usr/bin/env python3
"""Графики для слайдов об инициализации: ``talk-clusters.pdf``, ``talk-start.pdf``, ``talk-runs-*.pdf`` и ``talk-run8-*.pdf``, ``talk-row*.pdf``, ``talk-em*.pdf``, ``talk-multistart.pdf``.

Выборки, зерна и настройки те же, что в ``figures/initializers_plots.py``. Скрипт также печатает таблицу правдоподобий
для слайда об инициализации.
Запуск из окружения библиотеки: ``python seminar/figures/talk_plots.py``.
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
    KMeansPartitioner,
    RandomCentersPartitioner,
    RefiningInitializer,
)
from pysatl_mpest.initializers.cluster.matchers import HungarianMatcher
from pysatl_mpest.optimizers import ScipyNelderMead

OUT = Path(__file__).resolve().parent
NORMAL = ParametricFamilyRegister.get(FamilyName.NORMAL)
EXPONENTIAL = ParametricFamilyRegister.get(FamilyName.EXPONENTIAL)
FAMILIES = [NORMAL, NORMAL, EXPONENTIAL]
SHADES = ["#d0d0d0", "#707070", "#a8a8a8"]
SIZE = (1.65, 0.85)
N_INIT = 10

for path in font_manager.findSystemFonts():
    if Path(path).name == "cmunss.otf":
        font_manager.fontManager.addfont(path)
plt.rcParams.update({"font.family": "CMU Sans Serif", "font.size": 8, "font.weight": 500, "axes.unicode_minus": True})


class PrintingMatcher(HungarianMatcher):
    """Печатает таблицу, по которой выбирается соответствие."""

    def match(self, table):
        assignment = super().match(table)
        for j in range(table.k):
            print("семейство", j + 1, [round(table.loglikelihood(j, c), 1) for c in range(table.k)])
        print("кластеры семейств:", np.asarray(assignment) + 1)
        return assignment


def axes():
    fig, ax = plt.subplots(figsize=SIZE)
    ax.set(xlim=(-12, 12), ylim=(0, 0.215), yticks=[], xticks=[-10, 0, 10])
    ax.set_xlabel("x", labelpad=-7, x=1.0)
    ax.tick_params(length=2, pad=1.5, labelsize=7)
    ax.spines[["top", "right", "left"]].set_visible(False)
    return fig, ax


def save(fig, name):
    fig.subplots_adjust(left=0.02, right=0.96, top=0.98, bottom=0.2)
    fig.savefig(OUT / name, metadata={"CreationDate": None})
    plt.close(fig)


def clusters():
    """Один запуск инициализации по кластерам."""

    rng = np.random.default_rng(42)
    X = np.concatenate([rng.normal(-8, 1, 200), rng.normal(-3, 0.7, 200), rng.exponential(2, 300)])
    bins = np.linspace(-12, 12, 61)

    H = KMeansPartitioner().partition(X, 3, np.random.default_rng(42))
    labels = np.argmax(H, axis=1)
    order = np.argsort([X[labels == c].mean() for c in range(3)])
    fig, ax = axes()
    for place, (c, shade) in enumerate(zip(order, SHADES), start=1):
        part = X[labels == c]
        print("кластер", place, len(part), round(part.min(), 2), round(part.max(), 2))
        ax.hist(part, bins=bins, weights=np.full(len(part), 1 / len(X) / (bins[1] - bins[0])), color=shade)
    for x, y, text in [(-8, 0.15, "1"), (-5.3, 0.17, "2"), (4.2, 0.1, "3")]:
        ax.text(x, y, text, ha="center", fontsize=9)
    save(fig, "talk-clusters.pdf")

    start = ClusterInitializer(KMeansPartitioner(), matcher=PrintingMatcher()).initialize(X, FAMILIES, random_state=42)
    print([(round(w, 2), c.parameters) for w, c in zip(start.weights, start)])
    grid = np.linspace(-12, 12, 1201)
    fig, ax = axes()
    ax.hist(X, bins=bins, density=True, color="#dcdcdc")
    ax.plot(grid, start.pdf(grid), color="black", linewidth=1)
    save(fig, "talk-start.pdf")


def density(X, mixture, name):
    """Плотность смеси поверх гистограммы выборки из шести компонент."""

    grid = np.linspace(-24, 24, 1201)
    fig, ax = axes()
    ax.hist(X, bins=np.linspace(-24, 24, 81), density=True, color="#dcdcdc")
    ax.plot(grid, mixture.pdf(grid), color="black", linewidth=1)
    ax.set(xlim=(-24, 24), ylim=(0, 0.1), xticks=[-20, 0, 20])
    save(fig, name)


def compare(numbers, scores):
    """Правдоподобие всех запусков до и после уточнения на одном графике."""

    fig, ax = plt.subplots(figsize=(5.4, 2.3))
    ax.vlines(numbers, scores["before"], scores["after"], color="#a8a8a8", linewidth=1)
    for name, face, offset in [("before", "white", -13), ("after", "black", 7)]:
        values = scores[name]
        ax.plot(numbers, values, "o", color="black", markerfacecolor=face, markersize=5)
        best = int(np.argmax(values))
        ax.annotate("лучший", (numbers[best], values[best]), textcoords="offset points", xytext=(0, offset), ha="center", fontsize=10)
    ax.set_xlabel("номер запуска", fontsize=10)
    ax.set_ylabel("ln L", fontsize=10)
    ax.set(xticks=numbers, ylim=(-3320, -2840), yticks=[-3300, -3100, -2900])
    ax.tick_params(labelsize=10)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(pad=0.3)
    fig.savefig(OUT / "talk-multistart.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def runs():
    """Десять запусков мультистарта: до уточнения, после 20 итераций EM и выбранная смесь."""

    truth = MixtureModel([NORMAL(mu=m, sigma=1) for m in [-20, -14, -4, 0, 9, 20]])
    X = truth.generate(size=900, random_state=3)
    start = ClusterInitializer(RandomCentersPartitioner())
    em = EM(breakpointers=[StepBreakpointer(20)], pruners=[], optimizer=ScipyNelderMead())
    numbers = np.arange(1, N_INIT + 1)
    grid = np.linspace(-24, 24, 1201)
    scores = {}
    for name, initializer in [("before", start), ("after", RefiningInitializer(start, em))]:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            mixtures = [
                initializer.initialize(X, [NORMAL] * 6, random_state=child)
                for child in np.random.default_rng(0).spawn(N_INIT)
            ]
        values = np.array([mixture.loglikelihood(X) for mixture in mixtures])
        best = int(np.argmax(values))
        scores[name] = values
        print(name, np.round(values, 1), "лучший", best + 1)
        fig, ax = plt.subplots(figsize=SIZE)
        others = numbers != best + 1
        ax.plot(numbers[others], values[others], "o", color="black", markerfacecolor="white", markersize=3.5)
        ax.plot(numbers[best], values[best], "o", color="black", markersize=5)
        # Общий масштаб, чтобы графики до и после уточнения можно было сравнить
        ax.set(xlim=(0.3, 10.7), ylim=(-3320, -2850), yticks=[], xticks=[1, 6, 8, 10])
        ax.set_ylabel("ln L", labelpad=2)
        ax.tick_params(length=2, pad=1.5, labelsize=7)
        ax.spines[["top", "right"]].set_visible(False)
        fig.subplots_adjust(left=0.12, right=0.98, top=0.98, bottom=0.2)
        fig.savefig(OUT / f"talk-runs-{name}.pdf", metadata={"CreationDate": None})
        plt.close(fig)

        # Отдельные запуски без осей для слайда, где они показаны строками
        panels = [(run, (1.6, 0.47), f"talk-row{run}-{name}.pdf") for run in (5, 6, 8)]
        # Крупнее, для слайда с постановкой задачи
        if name == "after":
            panels += [(run, (2.55, 0.85), f"talk-em{run}.pdf") for run in (5, 8)]
        for run, size, file in panels:
            fig, ax = plt.subplots(figsize=size)
            ax.hist(X, bins=np.linspace(-24, 24, 81), density=True, color="#dcdcdc")
            ax.plot(grid, mixtures[run - 1].pdf(grid), color="black", linewidth=1)
            ax.set(xlim=(-24, 24), ylim=(0, 0.1), xticks=[], yticks=[])
            ax.spines[["top", "right", "left"]].set_visible(False)
            fig.subplots_adjust(left=0.01, right=0.99, top=0.99, bottom=0.03)
            fig.savefig(OUT / file, metadata={"CreationDate": None})
            plt.close(fig)

    density(X, mixtures[best], "talk-runs-best.pdf")
    compare(numbers, scores)

    # Восьмой запуск отдельно: до и после уточнения
    child = np.random.default_rng(0).spawn(N_INIT)[7]
    built = start.initialize(X, [NORMAL] * 6, random_state=child)
    print("восьмой запуск", round(built.loglikelihood(X), 1), round(mixtures[7].loglikelihood(X), 1))
    density(X, built, "talk-run8-before.pdf")
    density(X, mixtures[7], "talk-run8-after.pdf")


if __name__ == "__main__":
    clusters()
    runs()
