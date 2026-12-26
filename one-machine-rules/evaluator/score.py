import sys, json, time, random, secrets, hashlib, statistics as st, importlib.util, resource
import core
path = sys.argv[1]
digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
spec = importlib.util.spec_from_file_location("cand", path); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
tuning = core.split(20261225, 2)                      # 24, public
def regret(cost, opt): return (cost - opt) / max(1, opt)
topt = [core.optimum(t["jobs"]) for t in tuning]
rules = {}
for arm in ("uniform", "greedy", "archive"):
    for seed in range(5):
        calls = [0]
        def evaluate(rule):
            calls[0] += 1
            if calls[0] > 128: raise RuntimeError("budget")
            return st.mean(regret(core.cost(t["jobs"], c.schedule(rule, [j[:] for j in t["jobs"]])), o) for t, o in zip(tuning, topt))
        s = time.perf_counter(); cpu = time.process_time()
        rule = c.search(arm, seed, [[j[:] for j in t["jobs"]] for t in tuning], evaluate)
        rules[f"{arm}:{seed}"] = json.loads(json.dumps(rule))
        print(arm, seed, "calls", calls[0], "wall", round(time.perf_counter() - s, 2), "cpu", round(time.process_time() - cpu, 2), flush=True)
frozen = json.dumps(rules, sort_keys=True)
# Hidden instances do not exist until the candidate and its rules are frozen.
nonce = secrets.randbits(64)
hidden = core.split(nonce, 4)                         # 48
print("source", digest, "rules", hashlib.sha256(frozen.encode()).hexdigest(), "nonce", nonce)
opts, dpms = [], []
for h in hidden:
    s = time.perf_counter(); opts.append(core.optimum(h["jobs"])); dpms.append(1000 * (time.perf_counter() - s))
out = {}
def report(name, fn):
    r, ms, hit, bad, late = [], [], 0, 0, 0
    for h, o in zip(hidden, opts):
        s = time.perf_counter()
        try: v = core.cost(h["jobs"], fn([j[:] for j in h["jobs"]]))
        except Exception: bad += 1; v = None
        el = 1000 * (time.perf_counter() - s); ms.append(el); late += el > 50
        if v is None: r.append(None); continue
        assert v >= o; r.append(regret(v, o)); hit += v == o
    out[name] = {"regret": r, "hit": hit, "invalid": bad, "over50ms": late, "med_ms": st.median(ms), "max_ms": max(ms)}
for k, rule in rules.items(): report(k, lambda j: c.schedule(rule, j))
report("vns45", lambda j: core.vns(j, 1, 0.045))
report("edd", lambda j: [x[0] for x in sorted(j, key=lambda x: (x[3], x[0]))])
def summ(names):
    vals = [v for n in names for v in out[n]["regret"] if v is not None]
    print(f"{names[0].split(':')[0]:8} mean {st.mean(vals):.4f} worst {max(vals):.3f} hit {sum(out[n]['hit'] for n in names)}/{48*len(names)} invalid {sum(out[n]['invalid'] for n in names)} over50ms {sum(out[n]['over50ms'] for n in names)} med_ms {st.median(out[n]['med_ms'] for n in names):.3f}")
per = {}
for arm in ("uniform", "greedy", "archive"):
    names = [f"{arm}:{s}" for s in range(5)]; summ(names)
    per[arm] = [st.mean(out[n]["regret"][i] or 0 for n in names) for i in range(48)]
summ(["vns45"]); summ(["edd"])
boot = random.Random(1)
for base in ("uniform", "greedy"):
    diffs = [per[base][i] - per["archive"][i] for i in range(48)]
    means = sorted(st.mean(boot.choices(diffs, k=48)) for _ in range(4000))
    b = st.mean(per[base]); print(f"archive vs {base}: absolute gain {st.mean(diffs):.4f} CI95 [{means[100]:.4f},{means[3899]:.4f}] relative {st.mean(diffs)/b if b else 0:.1%}")
for reg in core.REGIMES:
    idx = [i for i, h in enumerate(hidden) if h["regime"] == reg]
    print(reg, {a: round(st.mean(per[a][i] for i in idx), 4) for a in per})
print("exact DP ms median", round(st.median(dpms), 2), "max", round(max(dpms), 2), "over50ms", sum(x > 50 for x in dpms))
print("peak_rss_kb", resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
json.dump({"digest": digest, "nonce": nonce, "rules": rules, "results": out}, open("receipt.json", "w"))
