"""Small, deterministic heuristic search for weighted tardiness schedules.

The module deliberately contains only bounded heuristics.  In particular, the
post-ordering improvement examines a fixed, small number of moves; it is not a
local search run to convergence.
"""

import random


# Each coordinate is sampled from this finite set by every arm.  Keeping the
# representation integer-only also makes rules easy to save as JSON.
_COEFFICIENTS = tuple(range(-4, 5))
_MODES = (0, 1, 2)  # none, adjacent swaps, insertions
_BUDGETS = (0, 4, 8, 12, 16)
_PASSES = (1, 2)


def _normalise(rule):
    """Return a safe, canonical version of a possibly hand-made rule."""
    if not isinstance(rule, dict):
        rule = {}
    weights = rule.get("weights", ())
    if not isinstance(weights, (list, tuple)):
        weights = ()
    values = []
    for value in weights[:6]:
        try:
            value = int(value)
        except (TypeError, ValueError):
            value = 0
        values.append(max(-4, min(4, value)))
    values += [0] * (6 - len(values))
    try:
        tie = int(rule.get("tie", 0)) % 4
    except (TypeError, ValueError):
        tie = 0
    improve = rule.get("improve", {})
    if not isinstance(improve, dict):
        improve = {}
    try:
        mode = int(improve.get("mode", 0))
    except (TypeError, ValueError):
        mode = 0
    mode = mode if mode in _MODES else 0
    try:
        budget = int(improve.get("budget", 0))
    except (TypeError, ValueError):
        budget = 0
    budget = min(_BUDGETS, key=lambda item: abs(item - budget))
    try:
        passes = int(improve.get("passes", 1))
    except (TypeError, ValueError):
        passes = 1
    passes = min(_PASSES, key=lambda item: abs(item - passes))
    return {
        "v": 1,
        "weights": values,
        "tie": tie,
        "improve": {"mode": mode, "budget": budget, "passes": passes},
    }


def _features(job):
    """Static, integer features.  Smaller priority scores are scheduled first."""
    _, processing, weight, due = job
    # The divisions are deliberately integer divisions: no platform-dependent
    # floating point ordering is involved.
    return (
        processing,
        due,
        -weight,
        (1000 * processing) // max(1, weight),
        (1000 * due) // max(1, weight),
        processing * weight,
    )


def _cost(order, by_id):
    elapsed = 0
    total = 0
    for job_id in order:
        _, processing, weight, due = by_id[job_id]
        elapsed += processing
        if elapsed > due:
            total += weight * (elapsed - due)
    return total


def _initial_order(rule, jobs):
    weights = rule["weights"]
    tie = rule["tie"]

    def key(job):
        job_id, processing, weight, due = job
        feature = _features(job)
        score = sum(a * b for a, b in zip(weights, feature))
        # These tie keys give the finite rule space useful different versions
        # of EDD, WSPT-ish, and stable-id tie breaking.
        alternatives = (
            (due, processing, -weight, job_id),
            ((1000 * processing) // max(1, weight), due, job_id),
            (-weight, due, processing, job_id),
            (job_id,),
        )
        return (score,) + alternatives[tie]

    return [job[0] for job in sorted(jobs, key=key)]


def _improve(order, by_id, improve):
    """Try at most budget * passes candidate moves, accepting only improvements."""
    mode = improve["mode"]
    budget = improve["budget"]
    if mode == 0 or budget == 0 or len(order) < 2:
        return order
    current = list(order)
    current_cost = _cost(current, by_id)
    n = len(current)
    for _ in range(improve["passes"]):
        tried = 0
        changed = False
        if mode == 1:
            candidates = ((i, i + 1) for i in range(n - 1))
        else:
            # Ordered pairs make this deterministic and cap insertion trials.
            candidates = ((source, target) for source in range(n)
                          for target in range(n) if source != target)
        for source, target in candidates:
            if tried >= budget:
                break
            tried += 1
            candidate = list(current)
            if mode == 1:
                candidate[source], candidate[target] = candidate[target], candidate[source]
            else:
                moved = candidate.pop(source)
                candidate.insert(target, moved)
            candidate_cost = _cost(candidate, by_id)
            if candidate_cost < current_cost:
                current, current_cost = candidate, candidate_cost
                changed = True
                break
        if not changed:
            break
    return current


def schedule(rule, jobs):
    """Build one deterministic non-preemptive schedule from a rule and jobs."""
    canonical = _normalise(rule)
    jobs = list(jobs)
    by_id = {job[0]: job for job in jobs}
    # Job ids are required to identify a permutation.  Failing clearly here is
    # preferable to silently producing an invalid schedule for malformed input.
    if len(by_id) != len(jobs):
        raise ValueError("job ids must be unique")
    order = _initial_order(canonical, jobs)
    return _improve(order, by_id, canonical["improve"])


def _random_rule(rng):
    return {
        "v": 1,
        "weights": [rng.choice(_COEFFICIENTS) for _ in range(6)],
        "tie": rng.randrange(4),
        "improve": {
            "mode": rng.choice(_MODES),
            "budget": rng.choice(_BUDGETS),
            "passes": rng.choice(_PASSES),
        },
    }


def _mutate(rule, rng):
    child = _normalise(rule)
    kind = rng.randrange(9)
    if kind < 6:
        child["weights"][kind] = rng.choice(_COEFFICIENTS)
    elif kind == 6:
        child["tie"] = rng.randrange(4)
    elif kind == 7:
        child["improve"]["mode"] = rng.choice(_MODES)
    else:
        child["improve"]["budget"] = rng.choice(_BUDGETS)
        child["improve"]["passes"] = rng.choice(_PASSES)
    return child


def _cross(left, right, rng):
    left, right = _normalise(left), _normalise(right)
    return {
        "v": 1,
        "weights": [left["weights"][i] if rng.randrange(2) else right["weights"][i]
                    for i in range(6)],
        "tie": left["tie"] if rng.randrange(2) else right["tie"],
        "improve": {
            key: left["improve"][key] if rng.randrange(2) else right["improve"][key]
            for key in ("mode", "budget", "passes")
        },
    }


def _distance(left, right):
    left, right = _normalise(left), _normalise(right)
    return (sum(a != b for a, b in zip(left["weights"], right["weights"])) +
            (left["tie"] != right["tie"]) +
            sum(left["improve"][key] != right["improve"][key]
                for key in ("mode", "budget", "passes")))


def search(arm, seed, tuning, evaluate):
    """Search the shared finite rule space with no more than 128 evaluations."""
    if arm not in ("uniform", "greedy", "archive"):
        raise ValueError("arm must be 'uniform', 'greedy', or 'archive'")
    # Materialising once permits callers to pass a generator without changing
    # search behaviour.  The search itself intentionally does not inspect job
    # values: evaluate is the sole judge for all three arms.
    list(tuning)
    rng = random.Random(seed)
    best_rule = None
    best_value = None

    def judge(rule):
        nonlocal best_rule, best_value
        rule = _normalise(rule)
        value = evaluate(rule)
        if best_value is None or value < best_value:
            best_rule, best_value = rule, value
        return value, rule

    if arm == "uniform":
        for _ in range(128):
            judge(_random_rule(rng))
        return best_rule

    if arm == "greedy":
        judge(_random_rule(rng))
        for _ in range(127):
            # Always mutate the one incumbent, even after an unsuccessful move.
            judge(_mutate(best_rule, rng))
        return best_rule

    # Archive: a fixed eight-rule archive balances quality and diversity.
    archive = []  # entries are (value, rule)
    for _ in range(8):
        value, rule = judge(_random_rule(rng))
        archive.append((value, rule))
    for _ in range(120):
        archive.sort(key=lambda entry: entry[0])
        parent = archive[rng.randrange(len(archive))][1]
        if rng.randrange(3) == 0 and len(archive) > 1:
            other = archive[rng.randrange(len(archive))][1]
            candidate = _mutate(_cross(parent, other, rng), rng)
        else:
            candidate = _mutate(parent, rng)
        value, rule = judge(candidate)
        # Preserve the candidate only if it is both competitive and distinct.
        closest = min(_distance(rule, old_rule) for _, old_rule in archive)
        if closest >= 2:
            archive.append((value, rule))
            archive.sort(key=lambda entry: entry[0])
            del archive[8:]
    return best_rule
