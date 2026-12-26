"""Study 2: tune the fixed policies' theta on TRAIN, pick on DEV, rerun study 1's search (is_head added) and its
random control, lock everything. Never touches the sealed families S1-S3. See PREREGISTRATION_STUDY2.md."""
import json, os, sys, time, random
import multiprocessing as mp
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import sim2
import policies2 as P2
import search as S1   # study 1's search loop, pointed at the study 2 simulator

S1.make_episode, S1.simulate, S1.summarize = sim2.make_episode, sim2.simulate, sim2.summarize
S1.OUT = "results"


def main():
    logf = open("results/search2.log", "a")
    def log(m):
        line = f"{time.strftime('%H:%M:%S')} {m}"; print(line, flush=True); logf.write(line + "\n"); logf.flush()
    fixed = {"whole_replies": ("top_k", [6])}
    for name, maker in (("cores_only", "cores_only"), ("first_sentence_only", "first_sentence_only")):
        rows = []
        for th in P2.THETAS:
            s = S1.eval_policy(getattr(P2, maker)(th), S1.TRAIN)
            rows.append((S1.score(s), th, s)); log(f"{name} theta {th} train p95 {s['p95']:.3f} mean {s['mean']:.3f} dead {s['dead_air_mean']:.3f}")
        top = sorted(rows, key=lambda r: r[0])[:3]
        dev = sorted(((S1.score(S1.eval_policy(getattr(P2, maker)(th), S1.DEV)), th) for _, th, _ in top))
        fixed[name] = (maker, [dev[0][1]]); log(f"{name}: picked theta {dev[0][1]} on dev")
    devs = {}
    for name, (maker, params) in fixed.items():
        fn = getattr(P2, maker)(*params)
        devs[name] = S1.eval_policy(fn, S1.DEV); log(f"{name} dev p95 {devs[name]['p95']:.3f} mean {devs[name]['mean']:.3f} dead {devs[name]['dead_air_mean']:.3f} waste {devs[name]['wasted_s']:.0f}")
    with mp.Pool(2) as pool:
        evo = S1.run_search("evolved", pool, log, random.Random(1))
        rnd = S1.run_search("random", pool, log, random.Random(2))
    def finalists(arch):
        out = []
        for sc, t, s in arch[:5]:
            d = S1.eval_policy(P2.P1.compile_tree(t), S1.DEV)
            out.append({"src": P2.P1.to_src(t), "tree": t, "train": s, "dev": d, "dev_score": S1.score(d)})
        return sorted(out, key=lambda r: r["dev_score"])
    ef, rf = finalists(evo), finalists(rnd)
    locked = {"locked_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "fixed": fixed, "fixed_dev": devs,
              "evolved": ef[0], "random_control": rf[0], "evals": {"evolved": len(evo), "random": len(rnd)}}
    json.dump(locked, open("results/locked2.json", "w"), indent=1, default=list)
    log(f"LOCKED evolved dev p95 {ef[0]['dev']['p95']:.3f} :: {ef[0]['src']}")
    log(f"random control dev p95 {rf[0]['dev']['p95']:.3f}")


if __name__ == "__main__":
    main()
