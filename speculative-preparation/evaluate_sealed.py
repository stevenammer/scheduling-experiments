"""ONE look at the sealed test, after results/locked.json exists. Paired bootstrap over episodes. See preregistration.md."""
import json
import random

from sim import make_episode, simulate, summarize
import policies as P


def as_tree(x):
    return tuple(as_tree(v) for v in x) if isinstance(x, list) else x


def p95(lats):
    s = sorted(lats)
    return s[int(0.95 * (len(s) - 1))]


def main():
    locked = json.load(open("results/locked.json"))
    B = locked["baselines"]
    pols = {
        "reactive": (P.reactive(), False),
        "B1_topk": (P.top_k(*B["B1_topk"]["params"]), False),
        "B2_value_cost": (P.value_per_cost(*B["B2_value_cost"]["params"]), False),
        "B3_deadline": (P.deadline_value(*B["B3_deadline"]["params"]), False),
        "random_control": (P.compile_tree(as_tree(locked["random_control"]["tree"])), False),
        "evolved": (P.compile_tree(as_tree(locked["evolved"]["tree"])), False),
        "cores_only_simple": (P.compile_tree(("-", ("*", ("f", "p"), ("f", "is_core")), ("c", 0.12))), False),
        "oracle": (P.oracle(), True),
    }
    best_base = locked["best_baseline_on_dev"]
    out = {"locked": locked["evolved"]["src"], "best_baseline": best_base, "families": {}}
    rng = random.Random(4242)
    for fam in ("T1", "T2", "T3"):
        eps = [make_episode(s, fam) for s in range(9000, 9100)]
        per = {name: [simulate(e, fn, oracle=orc) for e in eps] for name, (fn, orc) in pols.items()}
        fam_out = {name: summarize(rs) for name, rs in per.items()}
        # Paired bootstrap over episodes: resample episodes, recompute each policy's P95, take the relative change.
        diffs = []
        for _ in range(2000):
            idx = [rng.randrange(len(eps)) for _ in eps]
            ev = p95([x for i in idx for x in per["evolved"][i].latencies])
            bb = p95([x for i in idx for x in per[best_base][i].latencies])
            diffs.append((bb - ev) / bb)
        diffs.sort()
        rel = (fam_out[best_base]["p95"] - fam_out["evolved"]["p95"]) / fam_out[best_base]["p95"]
        fam_out["p95_improvement_vs_best_baseline"] = {"point": rel, "ci95": [diffs[50], diffs[1949]]}
        fam_out["mean_change_vs_best_baseline"] = (fam_out["evolved"]["mean"] - fam_out[best_base]["mean"]) / fam_out[best_base]["mean"]
        fam_out["dead_air_change_vs_best_baseline"] = fam_out["evolved"]["dead_air_mean"] - fam_out[best_base]["dead_air_mean"]
        out["families"][fam] = fam_out
        print(fam, {k: (round(v["p95"], 3), round(v["mean"], 3), round(v["wasted_s"])) for k, v in fam_out.items() if isinstance(v, dict) and "p95" in v})
        print("  evolved vs", best_base, "P95 improvement", round(rel * 100, 1), "% CI", [round(x * 100, 1) for x in (diffs[50], diffs[1949])])
    g1 = sum(1 for f in out["families"].values() if f["p95_improvement_vs_best_baseline"]["point"] >= 0.15 and f["p95_improvement_vs_best_baseline"]["ci95"][0] > 0) >= 2
    g2 = all(f["mean_change_vs_best_baseline"] <= 0.05 for f in out["families"].values())
    g3 = all(f["evolved"]["p95"] <= f["random_control"]["p95"] for f in out["families"].values())
    out["gate"] = {"1_p95_15pct_in_2_of_3_with_ci": g1, "2_mean_not_worse_5pct": g2, "3_beats_random_control": g3, "passed": g1 and g2 and g3}
    print("GATE", out["gate"])
    json.dump(out, open("results/sealed.json", "w"), indent=1)


if __name__ == "__main__":
    main()
