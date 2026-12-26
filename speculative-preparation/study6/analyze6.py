"""Study 6 analysis exactly as preregistered (H1 at N=10 and 12, H2 at N=12), plus secondaries and the
continuous extra-wait metric (reported, no gate)."""
import json, random
D = json.load(open("results/real6.json"))["rows"]
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
def cell(N, p): return {r["seed"]: r for r in D if r["N"] == N and r["policy"] == p}
rng = random.Random(4250); out = {}
def boot(N, a, b):
    A, Bc = cell(N, a), cell(N, b); seeds = sorted(set(A) & set(Bc)); n = len(seeds)
    st = lambda C, idx: p95([x for i in idx for x in C[seeds[i]]["lat"]])
    pt = (st(Bc, range(n)) - st(A, range(n))) / st(A, range(n)); ds = []
    for _ in range(2000):
        idx = [rng.randrange(n) for _ in range(n)]; a0 = st(A, idx); ds.append((st(Bc, idx) - a0) / a0)
    ds.sort(); return {"n": n, "point": pt, "ci95": [ds[50], ds[1949]]}
for N, pols in ((10, ("whole_replies", "first_sentence_only")), (12, ("reactive", "whole_replies", "first_sentence_only"))):
    out[N] = {}
    for p in pols:
        C = cell(N, p); lat = [x for r in C.values() for x in r["lat"]]; dead = [x for r in C.values() for x in r["dead"]]
        out[N][p] = {"episodes": len(C), "turns": len(lat), "p95": p95(lat), "mean": sum(lat) / len(lat), "dead_mean": sum(dead) / len(dead),
                     "real_render_s": sum(r["rendered_real_s"] for r in C.values()), "load_mean": sum(r["load"] for r in C.values()) / len(C)}
        print(N, p, {k: round(v, 3) for k, v in out[N][p].items()})
    out[N]["H1_first_vs_whole"] = boot(N, "whole_replies", "first_sentence_only")
    print(N, "H1 first vs whole P95", {k: (round(v * 100, 1) if isinstance(v, float) else [round(x * 100, 1) for x in v] if isinstance(v, list) else v) for k, v in out[N]["H1_first_vs_whole"].items()})
out["H2_whole_vs_reactive_12"] = boot(12, "reactive", "whole_replies")
print("H2 whole vs reactive @12", out["H2_whole_vs_reactive_12"])
out["H1_confirmed"] = all(out[N]["H1_first_vs_whole"]["ci95"][1] < 0 for N in (10, 12))
out["H2_confirmed"] = out["H2_whole_vs_reactive_12"]["ci95"][0] > 0
print("H1 confirmed", out["H1_confirmed"], "| H2 confirmed", out["H2_confirmed"])
json.dump(out, open("results/analysis6.json", "w"), indent=1)
