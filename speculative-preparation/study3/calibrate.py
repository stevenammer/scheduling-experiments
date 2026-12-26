"""Calibrate conformal thresholds on TRAIN (seeds 1000-1059): in-distribution (S3-style graphs, family C4) and shifted
(family A). Check coverage on DEV (2000-2059). Writes results/calibration.json. Never touches sealed seeds 6000-6049."""
import json, sim3, sim2
ALPHAS = (0.05, 0.1, 0.2)
train_in = sim3.calibration_samples([sim3.make_episode(s, 4) for s in range(1000, 1060)])
train_sh = sim3.calibration_samples([sim2.make_episode(s, "A") for s in range(1000, 1060)])
dev_in = sim3.calibration_samples([sim3.make_episode(s, 4) for s in range(2000, 2060)])
out = {"n_per_bucket_train": {k: len(v) for k, v in train_in.items()}, "in": {}, "shifted": {}}
for a in ALPHAS:
    q = sim3.conformal_thresholds(train_in, a)
    out["in"][str(a)] = {"q": q, "dev_coverage": sim3.coverage(dev_in, q)}
    print("in", a, {k: round(v, 3) for k, v in q.items()}, "dev cov", {k: round(c, 3) for k, (c, n) in sim3.coverage(dev_in, q).items()})
q = sim3.conformal_thresholds(train_sh, 0.1)
out["shifted"]["0.1"] = {"q": q, "dev_coverage": sim3.coverage(dev_in, q)}
print("shifted 0.1", {k: round(v, 3) for k, v in q.items()}, "dev cov", {k: round(c, 3) for k, (c, n) in sim3.coverage(dev_in, q).items()})
print("n per bucket", out["n_per_bucket_train"])
json.dump(out, open("results/calibration.json", "w"), indent=1)
