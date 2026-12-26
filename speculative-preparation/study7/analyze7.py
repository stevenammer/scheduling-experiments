"""Study 7 real-run analysis, as preregistered: G2 = mean extra wait beyond the bridge, first sentence vs whole
replies at the chosen N, paired bootstrap over episodes (2000), interval below zero. Plus the reported-only items."""
import json, random, statistics as st
D = json.load(open("results/real7.json")); P = json.load(open("results/prediction7.json"))
rows = D["rows"]; pols = ("reactive", "whole", "first")
by = {(r["seed"], r["policy"]): r for r in rows}
seeds = sorted({r["seed"] for r in rows if all((r["seed"], p) in by for p in pols)})
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
mean_extra = lambda p, idx: (lambda xs: sum(xs) / len(xs))([x for i in idx for x in by[(seeds[i], p)]["extra"]])
rng = random.Random(4251); n = len(seeds); ds = []
for _ in range(2000):
    idx = [rng.randrange(n) for _ in range(n)]; a = mean_extra("whole", idx); ds.append((mean_extra("first", idx) - a) / a)
ds.sort(); a0 = mean_extra("whole", range(n))
out = {"N": D["N"], "episodes": n, "G2": {"point": (mean_extra("first", range(n)) - a0) / a0, "ci95": [ds[50], ds[1949]]}, "policies": {}}
out["G2"]["pass"] = out["G2"]["ci95"][1] < 0
for p in pols:
    ex = [x for s in seeds for x in by[(s, p)]["extra"]]; lat = [x for s in seeds for x in by[(s, p)]["lat"]]; dead = [x for s in seeds for x in by[(s, p)]["dead"]]
    conc = [c for s in seeds for c in by[(s, p)]["concurrency"]]
    out["policies"][p] = {"turns": len(ex), "extra_mean": sum(ex) / len(ex), "extra_p95": p95(ex), "share_over_100ms": sum(x > 0.1 for x in ex) / len(ex),
                          "lat_p95": p95(lat), "lat_p99": sorted(lat)[int(0.99 * (len(lat) - 1))], "dead_mean": sum(dead) / len(dead),
                          "real_render_s": sum(by[(s, p)]["rendered_real_s"] for s in seeds), "render_median_s": st.median([x for s in seeds for x in by[(s, p)]["renders"]]),
                          "concurrency_share_3": sum(c == 3 for c in conc) / len(conc), "load_mean": sum(by[(s, p)]["load"] for s in seeds) / n,
                          "predicted_extra_mean": P["prediction"][p]["extra_mean"]}
    o = out["policies"][p]
    print(f"{p:8s} extra mean {o['extra_mean']:.3f} (pred {o['predicted_extra_mean']:.3f}) p95 {o['extra_p95']:.3f} >100ms {o['share_over_100ms']:.2f} | lat p95 {o['lat_p95']:.3f} p99 {o['lat_p99']:.3f} dead {o['dead_mean']:.3f} | render {o['real_render_s']:.0f}s med {o['render_median_s']:.2f} | 3-busy {o['concurrency_share_3']:.2f} load {o['load_mean']:.1f}")
# position effect (Latin square): mean extra by position, per policy
for p in ("whole", "first"):
    pos = {}
    for s in seeds:
        r = by[(s, p)]; pos.setdefault(r["position"], []).append(sum(r["extra"]) / len(r["extra"]))
    out["policies"][p]["by_position"] = {k: sum(v) / len(v) for k, v in pos.items()}
    print(p, "by position", {k: round(v, 3) for k, v in sorted(out["policies"][p]["by_position"].items())})
print("G2 first vs whole mean extra", round(out["G2"]["point"] * 100, 1), "% CI", [round(x * 100, 1) for x in out["G2"]["ci95"]], "PASS" if out["G2"]["pass"] else "FAIL")
json.dump(out, open("results/analysis7.json", "w"), indent=1)
