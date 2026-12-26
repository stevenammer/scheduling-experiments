"""Real-CPU check analysis (study 2 gate 3) and sim-vs-real agreement on the same seeds."""
import json, random, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, "..")
import sim2, policies2 as P2
D = json.load(open("results/realcpu_s3.json"))
rows = D["rows"]
pols = ["reactive", "whole_replies", "first_sentence_only"]
seeds = sorted({r["seed"] for r in rows if all(any(x["seed"] == r["seed"] and x["policy"] == p for x in rows) for p in pols)})
by = {(r["seed"], r["policy"]): r for r in rows}
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
stat = lambda p, idx, k="lat": p95([x for i in idx for x in by[(seeds[i], p)][k]])
out = {"episodes": len(seeds), "policies": {}}
for p in pols:
    lat = [x for s in seeds for x in by[(s, p)]["lat"]]; dead = [x for s in seeds for x in by[(s, p)]["dead"]]
    out["policies"][p] = {"turns": len(lat), "p95": p95(lat), "mean": sum(lat) / len(lat), "dead_mean": sum(dead) / len(dead),
                          "real_render_s": sum(by[(s, p)]["rendered_real_s"] for s in seeds),
                          "load_mean": sum(by[(s, p)]["load"] for s in seeds) / len(seeds)}
rng = random.Random(4245); n = len(seeds); ds = []
for _ in range(2000):
    idx = [rng.randrange(n) for _ in range(n)]
    a = stat("whole_replies", idx); ds.append((stat("first_sentence_only", idx) - a) / a)
ds.sort(); a = stat("whole_replies", range(n))
out["first_vs_whole_p95"] = {"point": (stat("first_sentence_only", range(n)) - a) / a, "ci95": [ds[50], ds[1949]]}
out["gate3_real_15pct"] = out["first_vs_whole_p95"]["point"] <= -0.15 and ds[1949] < 0
# Simulator prediction for the same seeds and policies (sim uses measured three-at-once timings)
th = D["theta"]; fn = {"reactive": P2.reactive(), "whole_replies": P2.top_k(6), "first_sentence_only": P2.first_sentence_only(th)}
out["sim_same_seeds"] = {p: sim2.summarize([sim2.simulate(sim2.make_episode(s, "S3"), fn[p]) for s in seeds]) for p in pols}
for p in pols:
    r, s = out["policies"][p], out["sim_same_seeds"][p]
    print(f"{p:20s} REAL p95 {r['p95']:.3f} mean {r['mean']:.3f} dead {r['dead_mean']:.3f} render {r['real_render_s']:.0f}s | SIM p95 {s['p95']:.3f} mean {s['mean']:.3f} dead {s['dead_air_mean']:.3f}")
print("first vs whole real P95", round(out["first_vs_whole_p95"]["point"] * 100, 1), "% CI", [round(x * 100, 1) for x in out["first_vs_whole_p95"]["ci95"]], "gate3", out["gate3_real_15pct"])
json.dump(out, open("results/realcpu_analysis.json", "w"), indent=1)
