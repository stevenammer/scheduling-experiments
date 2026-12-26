"""Bounded exhaustive check of THEOREM.md: Theorem 1 and Corollary 2 must hold on every integer timing in the grid;
each mutation must be refuted by a concrete counterexample. Integers stand for milliseconds (or any unit)."""
import itertools, json, sys

def simulate(r, p):
    """Direct playback semantics. r[0] is unused (sentence 1 is ready at 0); p[i] is sentence i+1's play time."""
    k = len(p); R = 0; S_prev = 0
    for j in range(1, k):
        R += r[j]
        S = max(S_prev + p[j - 1], R)
        S_prev = S
    P_k = sum(p[:-1])
    return S_prev - P_k if k > 1 else 0          # dead air

def prefix_terms(r, p):
    return [sum(r[1:j + 1]) - sum(p[:j]) for j in range(1, len(p))]

claims = {
    "T1 D = max(0, max_j (R_j - P_j))": lambda r, p, D: D == max([0] + prefix_terms(r, p)),
    "C2 no stall iff every prefix R_j <= P_j": lambda r, p, D: (D == 0) == all(t <= 0 for t in prefix_terms(r, p)),
}
mutations = {
    "M1 never stalls": lambda r, p, D: D == 0,
    "M2 no stall iff r_j <= p_{j-1} for every j": lambda r, p, D: (D == 0) == all(r[j] <= p[j - 1] for j in range(1, len(p))),
    "M3 no stall iff total r <= total p ahead": lambda r, p, D: (D == 0) == (sum(r[1:]) <= sum(p[:-1])),
    "M4 D = max_j (R_j - P_j) (no floor at 0)": lambda r, p, D: D == max(prefix_terms(r, p)) if len(p) > 1 else True,
    "M5 D = sum_j max(0, R_j - P_j)": lambda r, p, D: D == sum(max(0, t) for t in prefix_terms(r, p)),
}
K, V = int(sys.argv[1]) if len(sys.argv) > 1 else 5, int(sys.argv[2]) if len(sys.argv) > 2 else 4
results = {name: {"held": True, "cases": 0, "counterexample": None} for name in {**claims, **mutations}}
for k in range(2, K + 1):
    for vals in itertools.product(range(V + 1), repeat=2 * k - 1):
        r = (0,) + vals[:k - 1]; p = vals[k - 1:]
        D = simulate(r, p)
        for name, f in {**claims, **mutations}.items():
            res = results[name]; res["cases"] += 1
            if res["held"] and not f(r, p, D):
                res["held"] = False; res["counterexample"] = {"r_2..r_k": list(r[1:]), "p_1..p_k": list(p), "dead_air": D}
ok = all(results[c]["held"] for c in claims) and not any(results[m]["held"] for m in mutations)
for name, res in results.items():
    print(f"{'CLAIM ' if name in claims else 'MUTANT'} {name}: {'holds' if res['held'] else 'REFUTED by ' + json.dumps(res['counterexample'])} ({res['cases']} cases)")
print("PASS: claims hold on every case and every mutation is refuted" if ok else "FAIL")
json.dump({"K": K, "V": V, "results": results, "pass": ok}, open("check_result.json", "w"), indent=1)
