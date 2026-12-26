# search.py
# -*- coding: utf-8 -*-
"""
A tiny, deterministic rule‑based scheduler and a simple multi‑armed search
framework.

The module provides two public callables:

    schedule(rule, jobs) -> List[int]
        Build a schedule from a priority rule.  The rule is a JSON‑serialisable
        dict of integer coefficients (see below).  Jobs are given as a list of
        4‑tuples (id, p, w, d).  The function returns a permutation of the ids.

    search(arm, seed, tuning, evaluate) -> dict
        Find a good rule for the supplied *tuning* set.  The *arm* argument
        selects one of three simple optimisation strategies:
        ``"uniform"``, ``"greedy"``, ``"archive"``.
        *evaluate* is a callable that receives a rule dict and returns the mean
        regret on *tuning*.  It may be called at most 128 times.

Both functions rely only on the Python 3.10 standard library.
"""

from __future__ import annotations

import random
from typing import Callable, Dict, List, Tuple

# ----------------------------------------------------------------------
# Helper types
# ----------------------------------------------------------------------
Job = Tuple[int, int, int, int]          # (id, p, w, d)
Rule = Dict[str, int]                    # e.g. {"a": 1, "b": -2, "c": 0, "off": 3}


# ----------------------------------------------------------------------
# Scheduling -----------------------------------------------------------
# ----------------------------------------------------------------------
def _priority(job: Job, rule: Rule) -> int:
    """Compute the priority key for a job according to *rule*."""
    _, p, w, d = job
    a = rule.get("a", 0)
    b = rule.get("b", 0)
    c = rule.get("c", 0)
    off = rule.get("off", 0)
    # Linear combination of the three basic features.
    return a * p + b * w + c * d + off


def _cost(sequence: List[Job]) -> int:
    """Total weighted tardiness of a concrete job order."""
    time = 0
    total = 0
    for _, p, w, d in sequence:
        time += p
        tard = time - d
        if tard > 0:
            total += w * tard
    return total


def schedule(rule: Rule, jobs: List[Job]) -> List[int]:
    """
    Build a schedule from *rule*.

    1. Sort jobs by the linear priority defined by *rule* (stable tie‑break by id).
    2. Perform a very small bounded local improvement:
       a single forward pass that swaps adjacent jobs if it reduces the total
       weighted tardiness, limited to at most 10 successful swaps.

    The function returns the list of job ids in the final order.
    """
    # 1. Initial ordering -------------------------------------------------
    sorted_jobs = sorted(jobs, key=lambda j: (_priority(j, rule), j[0]))

    # 2. Bounded adjacent‑swap improvement --------------------------------
    max_swaps = 10
    swaps = 0
    n = len(sorted_jobs)
    # One forward pass; stop early if we hit the swap budget.
    i = 0
    while i < n - 1 and swaps < max_swaps:
        # Try swapping i and i+1
        before = _cost(sorted_jobs)
        # Perform tentative swap
        sorted_jobs[i], sorted_jobs[i + 1] = sorted_jobs[i + 1], sorted_jobs[i]
        after = _cost(sorted_jobs)
        if after < before:
            swaps += 1
            # keep the swap and move to next pair
            i += 1
        else:
            # revert swap
            sorted_jobs[i], sorted_jobs[i + 1] = sorted_jobs[i + 1], sorted_jobs[i]
            i += 1

    return [job[0] for job in sorted_jobs]


# ----------------------------------------------------------------------
# Rule space utilities -------------------------------------------------
# ----------------------------------------------------------------------
_COEF_BOUNDS = (-5, 5)          # inclusive bounds for each coefficient
_COEF_KEYS = ("a", "b", "c", "off")
_ARCHIVE_SIZE = 5               # fixed size for the archive arm
_EVAL_LIMIT = 128               # hard limit imposed by the problem statement


def _random_rule(rng: random.Random) -> Rule:
    """Generate a random rule within the bounded integer space."""
    return {k: rng.randint(*_COEF_BOUNDS) for k in _COEF_KEYS}


def _rule_tuple(rule: Rule) -> Tuple[int, int, int, int]:
    """Immutable representation for hashing / equality checks."""
    return tuple(rule.get(k, 0) for k in _COEF_KEYS)


def _mutate(rule: Rule, rng: random.Random) -> Rule:
    """Return a mutated copy of *rule* (change one coefficient by ±1)."""
    new_rule = rule.copy()
    # Choose a coefficient to modify
    key = rng.choice(_COEF_KEYS)
    delta = rng.choice((-1, 1))
    new_val = new_rule.get(key, 0) + delta
    lo, hi = _COEF_BOUNDS
    # Clamp to bounds
    new_rule[key] = max(lo, min(hi, new_val))
    return new_rule


def _crossover(parent1: Rule, parent2: Rule, rng: random.Random) -> Rule:
    """Simple integer crossover: average each coefficient and round."""
    child = {}
    for k in _COEF_KEYS:
        v = (parent1.get(k, 0) + parent2.get(k, 0)) // 2
        # Occasionally perturb to keep diversity
        if rng.random() < 0.1:
            v += rng.choice((-1, 1))
        lo, hi = _COEF_BOUNDS
        child[k] = max(lo, min(hi, v))
    return child


# ----------------------------------------------------------------------
# Search implementation ------------------------------------------------
# ----------------------------------------------------------------------
def search(
    arm: str,
    seed: int,
    tuning: List[List[Job]],
    evaluate: Callable[[Rule], float],
) -> Rule:
    """
    Find a rule using the specified *arm*.

    Parameters
    ----------
    arm : {"uniform", "greedy", "archive"}
        The optimisation strategy.
    seed : int
        Random seed for deterministic behaviour.
    tuning : list of job‑lists
        The set of instances used for evaluation.
    evaluate : callable
        ``evaluate(rule)`` returns the mean regret of *rule* on *tuning*.
        May be called at most 128 times.

    Returns
    -------
    Rule
        A JSON‑serialisable dictionary of integer coefficients.
    """
    rng = random.Random(seed)
    eval_count = 0

    def _eval(rule: Rule) -> float:
        nonlocal eval_count
        if eval_count >= _EVAL_LIMIT:
            raise RuntimeError("evaluate called more than 128 times")
        eval_count += 1
        return evaluate(rule)

    # ------------------------------------------------------------------
    # Uniform arm -------------------------------------------------------
    # ------------------------------------------------------------------
    if arm == "uniform":
        best_rule: Rule | None = None
        best_score = float("inf")
        while eval_count < _EVAL_LIMIT:
            cand = _random_rule(rng)
            score = _eval(cand)
            if score < best_score:
                best_score = score
                best_rule = cand
        return best_rule or _random_rule(rng)

    # ------------------------------------------------------------------
    # Greedy arm --------------------------------------------------------
    # ------------------------------------------------------------------
    if arm == "greedy":
        # Start from a random rule
        current = _random_rule(rng)
        best_score = _eval(current)
        while eval_count < _EVAL_LIMIT:
            cand = _mutate(current, rng)
            score = _eval(cand)
            if score < best_score:
                best_score = score
                current = cand
        return current

    # ------------------------------------------------------------------
    # Archive arm -------------------------------------------------------
    # ------------------------------------------------------------------
    if arm == "archive":
        archive: List[Tuple[Rule, float]] = []          # (rule, score)

        # --- Initialise archive with random distinct rules ----------------
        while len(archive) < _ARCHIVE_SIZE and eval_count < _EVAL_LIMIT:
            cand = _random_rule(rng)
            tup = _rule_tuple(cand)
            if any(_rule_tuple(r) == tup for r, _ in archive):
                continue
            score = _eval(cand)
            archive.append((cand, score))

        # Sort archive by score (ascending)
        archive.sort(key=lambda x: x[1])

        # --- Evolutionary loop -------------------------------------------
        while eval_count < _EVAL_LIMIT:
            # Select two parents (biased towards better ones)
            weights = [1.0 / (i + 1) for i in range(len(archive))]
            total = sum(weights)
            probs = [w / total for w in weights]
            parent_idxs = rng.choices(range(len(archive)), probs, k=2)
            p1, p2 = archive[parent_idxs[0]][0], archive[parent_idxs[1]][0]

            child = _crossover(p1, p2, rng)
            child = _mutate(child, rng)          # small mutation

            child_tup = _rule_tuple(child)
            if any(_rule_tuple(r) == child_tup for r, _ in archive):
                continue  # duplicate, skip

            child_score = _eval(child)

            # Insert if better than the worst in the archive
            if child_score < archive[-1][1]:
                archive[-1] = (child, child_score)
                archive.sort(key=lambda x: x[1])

        # Return the best rule in the archive
        return archive[0][0]

    raise ValueError(f"Unknown arm: {arm!r}")
