"""Step 1: tune k (whole replies) and theta (first sentence) per N on train 1000-1029; pick on dev 2000-2029."""
from common7 import *
out = {}
for N in NS:
    tr, dv = range(1000, 1030), range(2000, 2030)
    def pick(maker, grid):
        scored = sorted((extra_mean(run(N, tr, maker(v))), v) for v in grid)[:3]
        best = sorted((extra_mean(run(N, dv, maker(v))), v) for _, v in scored)[0]
        return {"value": best[1], "dev_extra_mean": best[0], "train_top3": scored}
    out[N] = {"whole_k": pick(P2.top_k, KS), "first_theta": pick(P2.first_sentence_only, THETAS)}
    print(N, out[N]["whole_k"]["value"], out[N]["first_theta"]["value"], flush=True)
save("tuned.json", {"tuned": out})
