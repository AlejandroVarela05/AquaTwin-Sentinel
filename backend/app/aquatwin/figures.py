"""Gráficas reproducibles. Cada figura lleva título, unidades, leyenda y una línea de fuente."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

COLORS = {"TBG-A": "#e4572e", "TBG-B": "#2e86ab", "TBG-C": "#3bb273", "P1": "#4b3f72", "P2": "#f18f01", "TOT": "#333333"}
plt.rcParams.update({"figure.dpi": 110, "font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})


def source_note(fig, text: str) -> None:
    fig.text(0.01, 0.005, text, fontsize=7, color="#555555", ha="left", va="bottom")


def clock_ticks(ax, t0=9, t1=20):
    ax.set_xlim(t0, t1)
    ax.set_xticks(range(t0, t1 + 1))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(t0, t1 + 1)], rotation=0)


def slide_flows(ts, p, title, path, events=(), src=""):
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for s in ("TBG-A", "TBG-B", "TBG-C"):
        ax.plot(ts["t_h"], ts[f"Q_{s}"], color=COLORS[s], lw=1.8, label=f"{s} (simulado)")
        lo, hi = p.v(f"toboganes.{s}.Q_min"), p.v(f"toboganes.{s}.Q_max")
        ax.axhspan(lo, hi, color=COLORS[s], alpha=0.07)
        ax.axhline(lo, color=COLORS[s], ls=":", lw=0.9)
    for t, lab in events:
        ax.axvline(t, color="k", ls="--", lw=0.8)
        ax.text(t + 0.05, ax.get_ylim()[1] * 0.95, lab, fontsize=7, va="top")
    ax.set_ylabel("Caudal en la tobera [L/s]")
    ax.set_xlabel("Hora del día")
    clock_ticks(ax)
    ax.set_title(title)
    ax.legend(loc="lower left", fontsize=7, ncol=3)
    source_note(fig, src or "Fuente: EPANET 2.2 (results/). Bandas sombreadas = ventana de caudal del caso (fuentes en model/parametros.yaml); línea punteada = Q_min.")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def bar(labels, values, ylabel, title, path, colors=None, src="", annotate=True, hline=None):
    fig, ax = plt.subplots(figsize=(7.2, 3.4))
    b = ax.bar(labels, values, color=colors or "#2e86ab")
    if annotate:
        for rect, v in zip(b, values):
            ax.text(rect.get_x() + rect.get_width() / 2, rect.get_height(), f"{v:.1f}", ha="center", va="bottom", fontsize=7)
    if hline is not None:
        ax.axhline(hline[0], color="k", ls="--", lw=0.8, label=hline[1])
        ax.legend(fontsize=7)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    source_note(fig, src)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def pump_curves(curves: dict, system_pts: dict, path, title, src=""):
    """curves: {label: (q, h)}; system_pts: {label: (q, h)} puntos de funcionamiento EPANET."""
    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    for lab, (q, h) in curves.items():
        ax.plot(q, h, marker="o", ms=3, lw=1.5, label=lab)
    for lab, (q, h) in system_pts.items():
        ax.plot([q], [h], marker="*", ms=12, ls="none", label=lab)
    ax.set_xlabel("Caudal Q [L/s]")
    ax.set_ylabel("Altura H [m]")
    ax.set_title(title)
    ax.legend(fontsize=7)
    source_note(fig, src or "Curvas: Lowara e-NSC, catálogo 50 Hz 4 polos, pág. 43 (clase A). Puntos: EPANET 2.2.")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path)
    plt.close(fig)


def line(x, ys: dict, xlabel, ylabel, title, path, src="", hlines=(), vlines=()):
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    for lab, y in ys.items():
        ax.plot(x, y, lw=1.6, label=lab, color=COLORS.get(lab.split()[0]))
    for v, lab in hlines:
        ax.axhline(v, ls="--", lw=0.8, color="k")
        ax.text(x[0] if len(x) else 0, v, lab, fontsize=7, va="bottom")
    for v, lab in vlines:
        ax.axvline(v, ls=":", lw=0.9, color="k")
        ax.text(v, ax.get_ylim()[1], lab, fontsize=7, va="top", rotation=90)
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.legend(fontsize=7)
    source_note(fig, src)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    fig.savefig(path)
    plt.close(fig)
