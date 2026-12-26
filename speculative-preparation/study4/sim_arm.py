"""Study 4 test 1: simulator, C6, fresh seeds 5000-5199."""
import json, random, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("..", "../study2", "../study3"):
    sys.path.insert(0, os.path.join(HERE, p))
import sim3, policies2 as P2
C = json.load(open(os.path.join(HERE, "../study3/results/calibration.json")))
q = {int(k): v for k, v in C["in"]["0.1"]["q"].items()}
pols = {"whole_replies": P2.top_k(6), "first_sentence_only": P2.first_sentence_only(0.0), "conformal_0.1": sim3.conformal_policy(q)}
seeds = list(range(5000, 5200))
eps = [sim3.make_episode(s, 6) for s in seeds]
R = {n: [sim3.simulate(e, f) for e in eps] for n, f in pols.items()}
p95 = lambda xs: sorted(xs)[int(0.95 * (len(xs) - 1))]
st = lambda n, idx: p95([x for i in idx for x in R[n][i].latencies])
rng = random.Random(4246); ds = []
for _ in range(2000):
    idx = [rng.randrange(len(eps)) for _ in eps]; a = st("whole_replies", idx); ds.append((st("first_sentence_only", idx) - a) / a)
ds.sort(); a = st("whole_replies", range(len(eps)))
summ = {n: sim3.summarize(rs) for n, rs in R.items()}
res = {"summary": summ, "first_vs_whole": {"point": (st("first_sentence_only", range(len(eps))) - a) / a, "ci95": [ds[50], ds[1949]]}}
res["pass"] = res["first_vs_whole"]["point"] <= -0.15 and ds[1949] < 0 and summ["first_sentence_only"]["dead_air_mean"] < summ["whole_replies"]["dead_air_mean"]
for n, s in summ.items():
    print(n, {k: round(v, 3) for k, v in s.items()})
print("first vs whole P95", round(res["first_vs_whole"]["point"] * 100, 1), "% CI", [round(x * 100, 1) for x in ds[50:51] + ds[1949:1950]], "PASS" if res["pass"] else "FAIL")
json.dump(res, open(os.path.join(HERE, "results/sim_arm.json"), "w"), indent=1)
