"""ONE look at study 3's sealed seeds (6000-6049 at every N). Capacity per policy, bootstrap CI on the capacity
difference, and sealed per-bucket coverage of the conformal sets."""
import json, random, sim3
import policies2 as P2
C = json.load(open("results/calibration.json"))
q = lambda arm, a: {int(k): v for k, v in C[arm][a]["q"].items()}
POL = {"reactive": (P2.reactive(), False), "whole_replies": (P2.top_k(6), False),
       "first_sentence_only": (P2.first_sentence_only(0.0), False),
       "conformal_0.05": (sim3.conformal_policy(q("in", "0.05")), False),
       "conformal_0.1": (sim3.conformal_policy(q("in", "0.1")), False),
       "conformal_0.2": (sim3.conformal_policy(q("in", "0.2")), False),
       "conformal_shifted_0.1": (sim3.conformal_policy(q("shifted", "0.1")), False),
       "oracle": (P2.oracle(), True)}
SEEDS = list(range(6000, 6050))


def p95(xs):
    s = sorted(xs); return s[int(0.95 * (len(s) - 1))]


def capacity(R, pol, idx):
    cap = 0
    for N in sim3.NS:
        lat = [x for i in idx for x in R[N][pol][i].latencies]
        dead = [x for i in idx for x in R[N][pol][i].dead_air]
        olat = [x for i in idx for x in R[N]["oracle"][i].latencies]
        if p95(lat) <= p95(olat) + 0.10 and sum(dead) / len(dead) <= 0.05:
            cap = N
        else:
            break
    return cap


def main():
    R, table = {}, {}
    for N in sim3.NS:
        eps = [sim3.make_episode(s, N) for s in SEEDS]
        R[N] = {name: [sim3.simulate(e, fn, oracle=o) for e in eps] for name, (fn, o) in POL.items()}
        table[N] = {name: sim3.summarize(rs) for name, rs in R[N].items()}
        print(N, {n: (round(v["p95"], 3), round(v["dead_air_mean"], 3), round(v["rendered_s"])) for n, v in table[N].items()}, flush=True)
    idx0 = list(range(len(SEEDS)))
    caps = {p: capacity(R, p, idx0) for p in POL}
    rng = random.Random(4244)
    boots = {p: [] for p in POL}
    for _ in range(1000):
        idx = [rng.randrange(len(SEEDS)) for _ in SEEDS]
        for p in POL:
            boots[p].append(capacity(R, p, idx))
    def diff_ci(a, b):
        d = sorted(x - y for x, y in zip(boots[a], boots[b])); return [d[25], d[974]]
    sealed_samples = sim3.calibration_samples([sim3.make_episode(s, 4) for s in SEEDS])
    cov = {a: sim3.coverage(sealed_samples, q("in", a)) for a in ("0.05", "0.1", "0.2")}
    cov_sh = sim3.coverage(sealed_samples, q("shifted", "0.1"))
    g1 = caps["conformal_0.1"] - caps["whole_replies"] >= 2 and diff_ci("conformal_0.1", "whole_replies")[0] > 0
    g2 = all(c is None or c >= 1 - float(a) - 0.02 for a in cov for c, n in cov[a].values())
    g3 = caps["conformal_0.1"] >= caps["first_sentence_only"]
    out = {"table": table, "capacity": caps,
           "capacity_diff_ci": {"conformal_0.1-whole": diff_ci("conformal_0.1", "whole_replies"),
                                "first-whole": diff_ci("first_sentence_only", "whole_replies"),
                                "conformal_0.1-first": diff_ci("conformal_0.1", "first_sentence_only")},
           "coverage": cov, "coverage_shifted_0.1": cov_sh,
           "gate": {"1_capacity_plus2_ci": g1, "2_coverage_holds": g2, "3_not_worse_than_first": g3}}
    print("capacity", caps); print("diff CIs", out["capacity_diff_ci"])
    print("coverage", {a: {k: round(c, 3) for k, (c, n) in v.items()} for a, v in cov.items()})
    print("coverage shifted", {k: round(c, 3) for k, (c, n) in cov_sh.items()})
    print("GATE", out["gate"])
    json.dump(out, open("results/sealed3.json", "w"), indent=1)


if __name__ == "__main__":
    main()
