"""
Test de l'AG sur trois fonctions benchmark (mail de M. Montemurro ;
définitions de la bibliothèque de S. Surjanovic et D. Bingham, Simon Fraser University) :
    Rastrigin (n = 10) : f(x) = 10 n + somme(x_i^2 - 10 cos(2 pi x_i)), x_i dans [-5,12 ; 5,12]
    Sphere    (n = 10) : f(x) = somme(x_i^2),                            x_i dans [-5,12 ; 5,12]
    Beale     (n = 2)  : f(x, y) = (1,5 - x + xy)^2 + (2,25 - x + xy^2)^2
                                   + (2,625 - x + xy^3)^2,                x, y dans [-4,5 ; 4,5]
Minimum global : f = 0, en x = 0 (Rastrigin, Sphere) et en (3 ; 0,5) (Beale).

Même AG et mêmes paramètres que pour le stratifié (config.py). Chaque variable
réelle est codée sur 16 bits : tous les codes sont valides et
    x = borne_inf + code * (borne_sup - borne_inf) / (2^16 - 1).

Utilisation (depuis le dossier "fonctions") :
    ../.venv/Scripts/python benchmark.py
Résultats dans results/benchmark/ : benchmark_convergence.png et benchmark.csv.
"""

import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config
import ga

N_BITS = 16                  # bits par variable réelle
SEEDS = [1, 2, 3]            # trois calculs par fonction


# --- Les trois fonctions, écrites pour une population entière (une ligne = un individu) ---
def rastrigin(x):
    return 10 * x.shape[1] + np.sum(x**2 - 10 * np.cos(2 * np.pi * x), axis=1)


def sphere(x):
    return np.sum(x**2, axis=1)


def beale(x):
    a, b = x[:, 0], x[:, 1]
    return (1.5 - a + a * b)**2 + (2.25 - a + a * b**2)**2 + (2.625 - a + a * b**3)**2


# nom, fonction, nombre de variables, bornes, optimum connu
PROBLEMS = [
    ("Rastrigin", rastrigin, 10, (-5.12, 5.12), np.zeros(10)),
    ("Sphere", sphere, 10, (-5.12, 5.12), np.zeros(10)),
    ("Beale", beale, 2, (-4.5, 4.5), np.array([3.0, 0.5])),
]


def decode(codes, bounds):
    """Codes entiers -> variables réelles dans [borne_inf ; borne_sup]."""
    lo, hi = bounds
    return lo + codes * (hi - lo) / (2**N_BITS - 1)


out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "benchmark")
os.makedirs(out_dir, exist_ok=True)

rows = []
fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
for ax, (name, f, n_var, bounds, x_opt) in zip(axes, PROBLEMS):
    for seed in SEEDS:
        best_codes, best_f, history = ga.run_ga(
            lambda codes: f(decode(codes, bounds)), n_var, N_BITS, 2**N_BITS,
            config.POP_SIZE, config.N_GENERATIONS, config.P_CROSSOVER,
            config.P_MUTATION, config.SELECTION_PRESSURE, seed, verbose=False)
        x_best = decode(best_codes, bounds)
        dist = float(np.linalg.norm(x_best - x_opt))
        rows.append({"fonction": name, "graine": seed, "f_min": best_f,
                     "distance_optimum": dist,
                     "x": " ".join(f"{v:.4f}" for v in x_best)})
        print(f"{name:9s} graine {seed} : f = {best_f:.3e}, |x - x*| = {dist:.3e}")

        # Courbes de la première graine seulement, pour garder la figure lisible
        if seed == SEEDS[0]:
            gens = [h["generation"] for h in history]
            ax.semilogy(gens, [h["min"] for h in history], linewidth=2.0, label="Meilleur")
            ax.semilogy(gens, [h["mean"] for h in history], "--", label="Moyenne")
    ax.set_title(f"{name} (n = {n_var})", fontweight="bold")
    ax.set_xlabel("Génération")
    ax.grid(True, which="both", linestyle=":")
    ax.legend()
axes[0].set_ylabel("f (échelle log)")
fig.tight_layout()
fig.savefig(os.path.join(out_dir, "benchmark_convergence.png"), dpi=300)
plt.close(fig)

with open(os.path.join(out_dir, "benchmark.csv"), "w", newline="", encoding="utf-8-sig") as fcsv:
    writer = csv.DictWriter(fcsv, fieldnames=list(rows[0]), delimiter=";")
    writer.writeheader()
    writer.writerows(rows)
