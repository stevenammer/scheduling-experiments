"""Study 8 analysis exactly as preregistered. H1: mean extra wait, first vs whole, paired bootstrap (2000) over episodes,
interval below zero. H2: blowups (episode mean extra > 0.5 s), exact one-sided McNemar on paired episodes, p < 0.05."""
import json, random, math
D = json.load(open("results/real8.json")); by = {(r["seed"], r["policy"]): r for r in D["rows"]}
seeds = sorted({s for s, p in by if (s, "whole") in by and (s, "first") in by})
em = lambda p, i: sum(by[(seeds[i], p)]["extra"]) / len(by[(seeds[i], p)]["extra"])
def mean_extra(p, idx): xs = [x for i in idx for x in by[(seeds[i], p)]["extra"]]; return sum(xs) / len(xs)
rng = random.Random(4253); n = len(seeds); ds = []
for _ in range(2000):
    idx = [rng.randrange(n) for _ in range(n)]; a = mean_extra("whole", idx); ds.append((mean_extra("first", idx) - a) / a)
ds.sort(); a0 = mean_extra("whole", range(n)); pt = (mean_extra("first", range(n)) - a0) / a0
bw = [em("whole", i) > 0.5 for i in range(n)]; bf = [em("first", i) > 0.5 for i in range(n)]
b = sum(w and not f for w, f in zip(bw, bf)); c = sum(f and not w for w, f in zip(bw, bf))
p_mcnemar = sum(math.comb(b + c, k) for k in range(b, b + c + 1)) / 2 ** (b + c) if b + c else 1.0
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
out = {"episodes": n, "H1": {"point": pt, "ci95": [ds[50], ds[1949]], "pass": ds[1949] < 0},
       "H2": {"blowups_whole": sum(bw), "blowups_first": sum(bf), "discordant_whole_only": b, "discordant_first_only": c, "p_one_sided": p_mcnemar,
              "pass": sum(bw) > sum(bf) and p_mcnemar < 0.05}, "policies": {}}
for p in ("whole", "first"):
    lat = [x for s in seeds for x in by[(s, p)]["lat"]]; ex = [x for s in seeds for x in by[(s, p)]["extra"]]; dead = [x for s in seeds for x in by[(s, p)]["dead"]]
    out["policies"][p] = {"extra_mean": sum(ex) / len(ex), "lat_p95": p95(lat), "lat_p99": sorted(lat)[int(0.99 * (len(lat) - 1))], "dead_mean": sum(dead) / len(dead),
                          "share_over_100ms": sum(x > 0.1 for x in ex) / len(ex), "real_render_s": sum(by[(s, p)]["rendered_real_s"] for s in seeds),
                          "by_position": {str(k): sum(em(p, i) for i in range(n) if by[(seeds[i], p)]["position"] == k) / max(1, sum(1 for i in range(n) if by[(seeds[i], p)]["position"] == k)) for k in (0, 1)}}
print(json.dumps(out, indent=1)); json.dump(out, open("results/analysis8.json", "w"), indent=1)
