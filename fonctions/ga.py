"""
Algorithme génétique standard à codage binaire (P1 slides 48-53 ; P2 slide 50).

Vocabulaire : un individu = une solution (20 angles, ou n variables réelles
pour les fonctions benchmark) ; un gène = une variable, codée sur n_bits bits.

L'AG ne manipule que des codes entiers (0 .. 2^n_bits - 1). C'est la fonction
`evaluate`, fournie par l'appelant, qui traduit les codes en variables
(angles ou réels) et renvoie le coût de chaque individu.

Si seuls les n_valid premiers codes ont un sens (cas des angles : 180 valeurs
pour 256 codes sur 8 bits), un code invalide créé par croisement ou mutation
est REJETÉ : l'enfant garde le gène de son parent (le modulo ferait tirer
certaines valeurs deux fois plus souvent que les autres).
"""

import numpy as np

import fitness as fit


# =============================================================================
# 1. CONVERSIONS BITS <-> CODES
# =============================================================================
def bits_to_codes(pop_bits, n_genes, n_bits):
    """Bits (N, n_genes*n_bits) -> codes entiers (N, n_genes)."""
    genes = pop_bits.reshape(pop_bits.shape[0], n_genes, n_bits)
    weights = 2 ** np.arange(n_bits - 1, -1, -1)           # [2^(n-1), ..., 2, 1]
    return genes @ weights                                 # somme bit x poids


def codes_to_bits(codes, n_bits):
    """Codes entiers (N, n_genes) -> bits (N, n_genes*n_bits)."""
    shifts = np.arange(n_bits - 1, -1, -1)
    bits = (codes[..., None] >> shifts) & 1                # bit j = (code >> j) & 1
    return bits.reshape(codes.shape[0], -1).astype(np.int8)


# =============================================================================
# 2. OPÉRATEURS GÉNÉTIQUES
# =============================================================================
def init_population(pop_size, n_genes, n_bits, n_valid, rng):
    """Population initiale : chaque gène est tiré parmi les n_valid codes valides."""
    codes = rng.integers(0, n_valid, size=(pop_size, n_genes))
    return codes_to_bits(codes, n_bits)


def roulette_selection(pop_bits, fit_values, rng):
    """
    Roue de loterie biaisée : l'individu i est tiré avec la probabilité
    f_i / somme(f_j). N tirages avec remise.
    """
    probs = fit_values / np.sum(fit_values)
    indices = rng.choice(len(pop_bits), size=len(pop_bits), replace=True, p=probs)
    return pop_bits[indices].copy()


def crossover_population(parents, p_crossover, rng):
    """
    Croisement en un point : les parents sont pris deux par deux ; avec la
    probabilité pc, on coupe au hasard dans la chaîne de bits et on échange les fins.
    L'enfant i commence toujours par les bits du parent i.
    """
    children = parents.copy()
    pop_size, n_bits_total = parents.shape
    for i in range(0, pop_size - 1, 2):
        if rng.random() < p_crossover:
            cut = rng.integers(1, n_bits_total)
            children[i] = np.concatenate([parents[i][:cut], parents[i + 1][cut:]])
            children[i + 1] = np.concatenate([parents[i + 1][:cut], parents[i][cut:]])
    return children


def mutate_population(pop_bits, p_mutation, n_genes, n_bits, rng):
    """
    Mutation : chaque gène mute avec la probabilité pm ; on inverse alors un
    bit tiré au hasard dans ce gène.
    """
    mask = rng.random((pop_bits.shape[0], n_genes)) < p_mutation
    rows, genes = np.nonzero(mask)                       # gènes qui mutent
    bit_pos = genes * n_bits + rng.integers(0, n_bits, size=rows.size)
    mutated = pop_bits.copy()
    mutated[rows, bit_pos] = 1 - mutated[rows, bit_pos]  # 0 <-> 1
    return mutated


def reject_invalid_genes(children, parents, n_genes, n_bits, n_valid):
    """Tout gène d'enfant de code >= n_valid reprend le gène du parent au même endroit."""
    child_codes = bits_to_codes(children, n_genes, n_bits)
    parent_codes = bits_to_codes(parents, n_genes, n_bits)
    invalid = child_codes >= n_valid
    child_codes[invalid] = parent_codes[invalid]
    return codes_to_bits(child_codes, n_bits)


# =============================================================================
# 3. BOUCLE PRINCIPALE (P1 slide 48)
# =============================================================================
def run_ga(evaluate, n_genes, n_bits, n_valid, pop_size, n_generations,
           p_crossover, p_mutation, selection_pressure, seed, verbose=True):
    """
    AG standard avec élitisme.
    evaluate(codes) : codes entiers (N, n_genes) -> coûts (N,), à minimiser.
    Renvoie les codes du meilleur individu, son coût et l'historique des
    statistiques de la population (une entrée par génération).
    """
    rng = np.random.default_rng(seed)

    # Génération 0
    pop_bits = init_population(pop_size, n_genes, n_bits, n_valid, rng)
    costs = evaluate(bits_to_codes(pop_bits, n_genes, n_bits))
    history = []

    for gen in range(n_generations):
        # A. Meilleur individu courant, gardé pour l'élitisme
        best_idx = int(np.argmin(costs))
        best_bits = pop_bits[best_idx].copy()
        best_cost = float(costs[best_idx])

        # B. Statistiques de la population
        history.append({"generation": gen, "min": best_cost, "mean": float(np.mean(costs)),
                        "max": float(np.max(costs)), "std": float(np.std(costs))})
        if verbose and (gen == 0 or (gen + 1) % 50 == 0):
            print(f"Gen {gen + 1:3d}/{n_generations} | meilleur coût = {best_cost:.4e}")

        # C. Reproduction : fitness -> sélection -> croisement -> mutation -> rejet
        fit_vals = fit.fitness(costs, selection_pressure)
        parents = roulette_selection(pop_bits, fit_vals, rng)
        offspring = crossover_population(parents, p_crossover, rng)
        offspring = mutate_population(offspring, p_mutation, n_genes, n_bits, rng)
        offspring = reject_invalid_genes(offspring, parents, n_genes, n_bits, n_valid)
        offspring_costs = evaluate(bits_to_codes(offspring, n_genes, n_bits))

        # D. Élitisme : le pire enfant est remplacé par le meilleur de la génération précédente
        worst_idx = int(np.argmax(offspring_costs))
        offspring[worst_idx] = best_bits
        offspring_costs[worst_idx] = best_cost

        # E. Les enfants deviennent la génération courante
        pop_bits = offspring
        costs = offspring_costs

    best_idx = int(np.argmin(costs))
    return bits_to_codes(pop_bits, n_genes, n_bits)[best_idx], float(costs[best_idx]), history
