"""Step 2: ONE look at sealed seeds 8000-8199 per N."""
import json
from common7 import *
import sim3
T = json.load(open(os.path.join(HERE, "results/tuned.json")))["tuned"]
C = json.load(open(os.path.join(HERE, "results/conformal_q.json"))) if os.path.exists(os.path.join(HERE, "results/conformal_q.json")) else None
rng = random.Random(4249); seeds = range(8000, 8200); out = {}
for N in NS:
    t = T[str(N)]
    pols = {"reactive": (P2.reactive(), False), "whole": (P2.top_k(t["whole_k"]["value"]), False),
            "first": (P2.first_sentence_only(t["first_theta"]["value"]), False), "oracle": (P2.oracle(), True)}
    if C:
        pols["conformal_0.1"] = (sim3.conformal_policy({int(k): v for k, v in C["q"]["0.1"].items()}), False)
    R = {n: run(N, seeds, f, o) for n, (f, o) in pols.items()}
    out[N] = {"summary": {n: sim7.summarize(rs) for n, rs in R.items()}, "first_vs_whole_extra": paired(R["whole"], R["first"], rng)}
    s = out[N]["summary"]
    print(N, {n: (round(v["extra_mean"], 3), round(v["p95"], 3)) for n, v in s.items()}, out[N]["first_vs_whole_extra"], flush=True)
g1 = sum(1 for N in NS if out[N]["first_vs_whole_extra"]["ci95"][1] < 0) >= 3
save("sealed7.json", {"results": out, "G1": g1}); print("G1", g1)
