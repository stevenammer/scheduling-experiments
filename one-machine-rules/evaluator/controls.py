"""Prove the grader before any candidate is scored."""
import random, core

hand = [[0, 3, 2, 2], [1, 2, 5, 2]]
assert core.cost(hand, [0, 1]) == 17 and core.cost(hand, [1, 0]) == 6 and core.optimum(hand) == 6
for bad in ([0, 0], [0], [0, 1, 1], [0, 2], None):
    try: core.cost(hand, bad)
    except ValueError: continue
    raise SystemExit(f"accepted bad order {bad}")
try: core.cost([[0, -1, 1, 1]], [0])
except ValueError: pass
else: raise SystemExit("accepted negative duration")

rng = random.Random(7); n_checked = 0; mutants = {"no_weight": 0, "negative_lateness": 0}
for regime in core.REGIMES:
    for n in (4, 5, 6, 7, 8):
        for _ in range(6):
            jobs = core.make(rng, regime, n); opt = core.optimum(jobs)
            assert opt == core.brute(jobs), "DP and enumeration disagree"
            order = [j[0] for j in jobs]; rng.shuffle(order); real = core.cost(jobs, order)
            assert real >= opt
            t = a = b = 0
            for i in order:
                _, p, w, d = jobs[i]; t += p; a += max(0, t - d); b += w * (t - d)
            mutants["no_weight"] += a != real; mutants["negative_lateness"] += b != real
            assert core.cost(jobs, core.vns(jobs, 1, 0.05)) >= opt
            n_checked += 1
assert all(mutants.values()), mutants
print("PASS", n_checked, "DP=enumeration; mutant detections", mutants)
