"""Step 5 (calibration part runs before step 2, which uses its thresholds): episode-level split conformal.
One uniformly chosen caller turn per episode, so samples are exchangeable across episodes (each episode draws its own
graph). usage: conformal7.py calibrate | test"""
import math, sys
from common7 import *
import sim3
from sim import DT

ALPHAS = ("0.05", "0.1", "0.2")


def samples(seeds):
    per = {i: [] for i in range(len(sim3.EDGES) + 2)}
    for s in seeds:
        ep = sim7.make_episode(s, 4)
        turns = [t for c in ep.calls for t in c]
        t = random.Random(s * 31 + 7).choice(turns)
        per[0].append(sim7.belief7(ep.graph, t, 0.0)[t.act])
        seen, j = set(), 1
        while j * DT < t.length:
            e = j * DT; bk = sim3.bucket(e)
            if bk not in seen:
                seen.add(bk); per[bk].append(sim7.belief7(ep.graph, t, e)[t.act])
            j += 1
    return per


if sys.argv[1] == "calibrate":
    cal = samples(range(30000, 33000))
    q = {a: sim3.conformal_thresholds(cal, float(a)) for a in ALPHAS}
    save("conformal_q.json", {"q": q, "n": {k: len(v) for k, v in cal.items()}})
    print({a: {k: round(v, 3) for k, v in qq.items()} for a, qq in q.items()})
else:
    q = json.load(open(os.path.join(HERE, "results/conformal_q.json")))["q"]
    te = samples(range(40000, 43000))
    res = {}
    for a in ALPHAS:
        qa = {int(k): v for k, v in q[a].items()}
        cov = sim3.coverage(te, qa); al = float(a)
        res[a] = {str(k): {"coverage": c, "n": n, "bar": 1 - al - 2 * math.sqrt(al * (1 - al) / n) if n else None,
                           "pass": (c is None) or c >= 1 - al - 2 * math.sqrt(al * (1 - al) / n)} for k, (c, n) in cov.items()}
        print(a, {k: (round(v["coverage"], 3), v["n"], v["pass"]) for k, v in res[a].items()})
    g3 = all(v["pass"] for a in res.values() for v in a.values())
    save("conformal_test.json", {"coverage": res, "G3": g3}); print("G3", g3)
