"""Step 3: choose the real-run N on TRAIN only, then write the simulator's prediction for the real seeds 5800-5811."""
import json
from common7 import *
T = json.load(open(os.path.join(HERE, "results/tuned.json")))["tuned"]
diff = {}
for N in (8, 10, 12):
    t = T[str(N)]
    diff[N] = extra_mean(run(N, range(1000, 1030), P2.top_k(t["whole_k"]["value"]))) - extra_mean(run(N, range(1000, 1030), P2.first_sentence_only(t["first_theta"]["value"])))
N = max(diff, key=diff.get); t = T[str(N)]
pred = {n: sim7.summarize(run(N, range(5800, 5812), f)) for n, f in
        {"reactive": P2.reactive(), "whole": P2.top_k(t["whole_k"]["value"]), "first": P2.first_sentence_only(t["first_theta"]["value"])}.items()}
print("train diffs", diff, "chosen N", N); print({n: round(v["extra_mean"], 3) for n, v in pred.items()})
save("prediction7.json", {"train_diffs": diff, "N": N, "k": t["whole_k"]["value"], "theta": t["first_theta"]["value"], "prediction": pred})
