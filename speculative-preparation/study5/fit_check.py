"""Fit check (NOT a test: this real data was already seen): busy-aware sim vs the two real runs on the same seeds."""
import json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim5, sim3, sim2, policies2 as P2
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
F = {"reactive": P2.reactive(), "whole_replies": P2.top_k(6), "first_sentence_only": P2.first_sentence_only(0.0)}
out = {}
for name, path, mk in (("study2 S3 4 calls", "../study2/results/realcpu_s3.json", lambda s: sim2.make_episode(s, "S3")),
                       ("study4 C6 6 calls", "../study4/results/real_arm.json", lambda s: sim3.make_episode(s, 6))):
    rows = json.load(open(path))["rows"]
    for pol in sorted({r["policy"] for r in rows}):
        rs = [r for r in rows if r["policy"] == pol]
        real = p95([x for r in rs for x in r["lat"]]); realm = sum(x for r in rs for x in r["lat"]) / sum(len(r["lat"]) for r in rs)
        sims = [sim5.simulate(mk(r["seed"]), F[pol]) for r in rs]
        s = sim3.summarize(sims)
        out[f"{name} {pol}"] = {"real_p95": real, "sim5_p95": s["p95"], "real_mean": realm, "sim5_mean": s["mean"]}
        print(f"{name:18s} {pol:20s} real p95 {real:.3f} sim5 {s['p95']:.3f} | mean real {realm:.3f} sim5 {s['mean']:.3f}")
json.dump(out, open("results/fit_check.json", "w"), indent=1)
