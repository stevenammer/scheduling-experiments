import json, random, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", "../study2", "../study3"):
    sys.path.insert(0, os.path.join(HERE, p))
import sim3, policies2 as P2
D = json.load(open(os.path.join(HERE, "results/real_arm.json")))
by = {(r["seed"], r["policy"]): r for r in D["rows"]}
seeds = sorted({s for s, p in by if (s, "whole_replies") in by and (s, "first_sentence_only") in by})
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
st = lambda p, idx: p95([x for i in idx for x in by[(seeds[i], p)]["lat"]])
rng = random.Random(4247); n = len(seeds); ds = []
for _ in range(2000):
    idx = [rng.randrange(n) for _ in range(n)]; a = st("whole_replies", idx); ds.append((st("first_sentence_only", idx) - a) / a)
ds.sort(); a = st("whole_replies", range(n))
out = {"episodes": n, "first_vs_whole": {"point": (st("first_sentence_only", range(n)) - a) / a, "ci95": [ds[50], ds[1949]]}, "policies": {}}
for p in ("whole_replies", "first_sentence_only"):
    lat = [x for s in seeds for x in by[(s, p)]["lat"]]; dead = [x for s in seeds for x in by[(s, p)]["dead"]]
    out["policies"][p] = {"turns": len(lat), "p95": p95(lat), "mean": sum(lat) / len(lat), "dead_mean": sum(dead) / len(dead),
                          "real_render_s": sum(by[(s, p)]["rendered_real_s"] for s in seeds), "load_mean": sum(by[(s, p)]["load"] for s in seeds) / n}
    print(p, {k: round(v, 3) for k, v in out["policies"][p].items()})
sim = {"whole_replies": P2.top_k(6), "first_sentence_only": P2.first_sentence_only(0.0)}
out["sim_same_seeds"] = {p: sim3.summarize([sim3.simulate(sim3.make_episode(s, 6), f) for s in seeds]) for p, f in sim.items()}
for p, s in out["sim_same_seeds"].items():
    print("  sim", p, round(s["p95"], 3), round(s["dead_air_mean"], 3))
f, w = out["policies"]["first_sentence_only"], out["policies"]["whole_replies"]
out["pass"] = out["first_vs_whole"]["point"] <= -0.15 and ds[1949] < 0 and f["dead_mean"] < w["dead_mean"]
print("REAL first vs whole P95", round(out["first_vs_whole"]["point"] * 100, 1), "% CI", [round(ds[50] * 100, 1), round(ds[1949] * 100, 1)], "PASS" if out["pass"] else "FAIL")
json.dump(out, open(os.path.join(HERE, "results/real_analysis.json"), "w"), indent=1)
