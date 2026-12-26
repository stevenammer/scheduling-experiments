"""DH-SCHED-01 evaluator: instances, exact oracle, scorer, classical baseline."""
import itertools, random, time

REGIMES = ("tight", "loose", "mixed", "tie")
SIZES = (8, 10, 12)

def make(rng, regime, n):
    if regime == "tie":
        p = [rng.choice((2, 4)) for _ in range(n)]; w = [rng.choice((1, 2)) for _ in range(n)]
    else:
        p = [rng.randint(1, 100) for _ in range(n)]; w = [rng.randint(1, 10) for _ in range(n)]
    P = sum(p)
    lo, hi = {"tight": (0.1, 0.5), "loose": (0.6, 1.1), "mixed": (0.0, 1.2), "tie": (0.3, 0.7)}[regime]
    d = [int(rng.uniform(lo, hi) * P) for _ in range(n)]
    if regime == "tie":
        d = [x - x % 4 for x in d]
    return [[i, p[i], w[i], d[i]] for i in range(n)]

def split(seed, per_cell):
    rng, out, seen = random.Random(seed), [], set()
    for regime in REGIMES:
        for n in SIZES:
            made = 0
            while made < per_cell:
                jobs = make(rng, regime, n)
                key = tuple(sorted(tuple(j[1:]) for j in jobs))
                if key not in seen:
                    seen.add(key); out.append({"regime": regime, "n": n, "jobs": jobs}); made += 1
    return out

def cost(jobs, order):
    by = {j[0]: j for j in jobs}
    if len(by) != len(jobs) or any(p <= 0 or w <= 0 or d < 0 for _, p, w, d in jobs):
        raise ValueError("bad instance")
    if not isinstance(order, (list, tuple)) or len(order) != len(jobs) or set(order) != set(by):
        raise ValueError("not a permutation")
    t = total = 0
    for i in order:
        _, p, w, d = by[i]; t += p; total += w * max(0, t - d)
    return total

def optimum(jobs):
    n = len(jobs); size = 1 << n
    T = [0] * size; best = [0] * size
    for s in range(1, size):
        low = s & -s
        T[s] = T[s ^ low] + jobs[low.bit_length() - 1][1]
        b, m, t = None, s, T[s]
        while m:
            bit = m & -m; m ^= bit
            _, _, w, d = jobs[bit.bit_length() - 1]
            v = best[s ^ bit] + (w * (t - d) if t > d else 0)
            if b is None or v < b:
                b = v
        best[s] = b
    return best[-1]

def brute(jobs):
    return min(cost(jobs, list(o)) for o in itertools.permutations([j[0] for j in jobs]))

def vns(jobs, seed, budget_s):
    """Multistart swap + insertion local search from EDD and ATC starts."""
    import math
    rng = random.Random(seed); end = time.perf_counter() + budget_s
    avg = sum(j[1] for j in jobs) / len(jobs)
    def atc():
        left, t, out = list(jobs), 0, []
        while left:
            j = max(left, key=lambda j: (j[2] / j[1] * math.exp(-max(0, j[3] - j[1] - t) / (2 * avg)), -j[0]))
            left.remove(j); out.append(j[0]); t += j[1]
        return out
    by = {j[0]: j for j in jobs}
    def c(o):
        t = z = 0
        for i in o:
            _, p, w, d = by[i]; t += p
            if t > d: z += w * (t - d)
        return z
    def descend(o, z):
        n = len(o); better = True
        while better and time.perf_counter() < end:
            better = False
            for a in range(n):
                for b in range(n):
                    if a == b: continue
                    for kind in (0, 1):
                        x = o[:]
                        if kind == 0: x[a], x[b] = x[b], x[a]
                        else: x.insert(b, x.pop(a))
                        v = c(x)
                        if v < z: o, z, better = x, v, True
                if time.perf_counter() >= end: break
        return o, z
    best = None
    for start in (atc(), [j[0] for j in sorted(jobs, key=lambda j: (j[3], j[0]))]):
        o, z = descend(start, c(start))
        if best is None or z < best[1]: best = (o, z)
    stall = 0
    while time.perf_counter() < end and stall < 40 and best[1] > 0:
        x = best[0][:]
        for _ in range(3):
            a, b = rng.sample(range(len(x)), 2); x[a], x[b] = x[b], x[a]
        o, z = descend(x, c(x))
        if z < best[1]: best, stall = (o, z), 0
        else: stall += 1
    return best[0]
