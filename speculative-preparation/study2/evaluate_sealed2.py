"""ONE look at study 2's sealed families (S1-S3, seeds 7000-7099), after results/locked2.json exists."""
import json, random, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sim2
import policies2 as P2


def p95(x):
    s = sorted(x); return s[int(0.95 * (len(s) - 1))]


def as_tree(x):
    return tuple(as_tree(v) for v in x) if isinstance(x, list) else x


def paired(per, a, b, rng, n_eps, stat):
    """Relative change of b vs a (negative = b lower), point and 95% CI, resampling episodes."""
    def val(name, idx):
        return stat(per[name], idx)
    pt = (val(b, range(n_eps)) - val(a, range(n_eps))) / val(a, range(n_eps))
    ds = []
    for _ in range(2000):
        idx = [rng.randrange(n_eps) for _ in range(n_eps)]
        va = val(a, idx); ds.append((val(b, idx) - va) / va if va else 0.0)
    ds.sort()
    return {"point": pt, "ci95": [ds[50], ds[1949]]}


P95 = lambda rs, idx: p95([x for i in idx for x in rs[i].latencies])
WASTE = lambda rs, idx: sum(rs[i].wasted for i in idx)


def main():
    L = json.load(open("results/locked2.json"))
    F = L["fixed"]
    pols = {"reactive": (P2.reactive(), False), "whole_replies": (P2.top_k(*F["whole_replies"][1]), False),
            "cores_only": (P2.cores_only(*F["cores_only"][1]), False),
            "first_sentence_only": (P2.first_sentence_only(*F["first_sentence_only"][1]), False),
            "evolved": (P2.P1.compile_tree(as_tree(L["evolved"]["tree"])), False),
            "random_control": (P2.P1.compile_tree(as_tree(L["random_control"]["tree"])), False),
            "oracle": (P2.oracle(), True)}
    rng = random.Random(4243)
    out = {"locked": {k: v for k, v in L.items() if k in ("fixed", "evals")}, "evolved_src": L["evolved"]["src"], "families": {}}
    for fam in ("S1", "S2", "S3"):
        eps = [sim2.make_episode(s, fam) for s in range(7000, 7100)]
        per = {n: [sim2.simulate(e, fn, oracle=o) for e in eps] for n, (fn, o) in pols.items()}
        fo = {n: sim2.summarize(rs) for n, rs in per.items()}
        for comp in ("whole_replies", "cores_only", "evolved"):
            fo[f"first_vs_{comp}_p95"] = paired(per, comp, "first_sentence_only", rng, len(eps), P95)
            fo[f"first_vs_{comp}_waste"] = paired(per, comp, "first_sentence_only", rng, len(eps), WASTE)
        fo["evolved_vs_first_p95"] = paired(per, "first_sentence_only", "evolved", rng, len(eps), P95)
        out["families"][fam] = fo
        print(fam, {n: (round(fo[n]["p95"], 3), round(fo[n]["mean"], 3), round(fo[n]["dead_air_mean"], 3), round(fo[n]["wasted_s"])) for n in pols})
        for comp in ("whole_replies", "cores_only"):
            r = fo[f"first_vs_{comp}_p95"]; print(f"  first vs {comp}: P95 {r['point']*100:+.1f}% CI {[round(x*100,1) for x in r['ci95']]}")
    fams = out["families"].values()
    win = lambda f, c: f[f"first_vs_{c}_p95"]["point"] <= -0.15 and f[f"first_vs_{c}_p95"]["ci95"][1] < 0
    g1 = sum(1 for f in fams if win(f, "whole_replies") and win(f, "cores_only")) >= 2
    g2 = all(f["first_sentence_only"]["dead_air_mean"] <= min(f["whole_replies"]["dead_air_mean"], f["cores_only"]["dead_air_mean"]) + 0.05 for f in fams)
    ev = sum(1 for f in fams if f["evolved_vs_first_p95"]["point"] <= -0.15 and f["evolved_vs_first_p95"]["ci95"][1] < 0) >= 2
    out["gate"] = {"1_p95_15pct_vs_both_in_2_of_3": g1, "2_dead_air_within_0.05s": g2, "evolved_beats_first_sentence": ev}
    print("GATE (sim part)", out["gate"])
    json.dump(out, open("results/sealed2.json", "w"), indent=1)


if __name__ == "__main__":
    main()
