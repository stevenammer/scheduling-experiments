"""Tune baselines, run the evolved search and the random-search control on TRAIN, pick on DEV, lock one policy.
Never touches the sealed test families. See preregistration.md."""
import json
import multiprocessing as mp
import os
import random
import sys
import time

from sim import make_episode, simulate, summarize
import policies as P

TRAIN = [(s, "A") for s in range(1000, 1060)]
DEV = [(s, "A") for s in range(2000, 2060)]
BUDGET = 1500
OUT = "results"

_EPS = {}


def _eps(split):
    key = tuple(split)
    if key not in _EPS:
        _EPS[key] = [make_episode(s, f) for s, f in split]
    return _EPS[key]


def score(summary):
    # Primary P95; mean breaks near-ties. Same scalar for every method.
    return summary["p95"] + 0.25 * summary["mean"]


def eval_policy(fn, split):
    return summarize([simulate(e, fn) for e in _eps(split)])


def _eval_tree(args):
    tree, split = args
    s = eval_policy(P.compile_tree(tree), split)
    return score(s) + 0.002 * P.size(tree), s


def tune_baselines(log):
    best = {}
    for name, grid in P.BASELINE_GRID.items():
        rows = []
        for maker, params in grid:
            s = eval_policy(P.MAKERS[maker](*params), TRAIN)
            rows.append((score(s), maker, params, s))
        rows.sort(key=lambda r: r[0])
        sc, maker, params, s = rows[0]
        best[name] = {"maker": maker, "params": list(params), "train": s}
        log(f"{name}: best {maker}{params} train p95 {s['p95']:.3f} mean {s['mean']:.3f}")
    return best


def run_search(kind, pool, log, rng):
    seen, archive = {}, []

    def evaluate(trees):
        todo = [t for t in trees if P.to_src(t) not in seen]
        for t, res in zip(todo, pool.map(_eval_tree, [(t, TRAIN) for t in todo])):
            seen[P.to_src(t)] = (res[0], t, res[1])
            archive.append(seen[P.to_src(t)])
        return [seen[P.to_src(t)] for t in trees]

    if kind == "random":
        trees = [P.random_tree(rng, rng.randint(2, 4)) for _ in range(BUDGET)]
        for i in range(0, BUDGET, 100):
            evaluate(trees[i:i + 100])
            log(f"random {min(i + 100, BUDGET)}/{BUDGET}: best {min(a[0] for a in archive):.3f}")
    else:
        pop = list(P.CLAUDE_SEEDS) + [P.random_tree(rng, rng.randint(2, 4)) for _ in range(47)]
        scored = evaluate(pop)
        gen = 0
        while len(seen) < BUDGET:
            gen += 1
            scored.sort(key=lambda r: r[0])
            elite = [r[1] for r in scored[:6]]
            def pick():
                a, b, c = rng.sample(scored, 3)
                return min((a, b, c), key=lambda r: r[0])[1]
            children = list(elite)
            while len(children) < 50:
                r = rng.random()
                child = P.crossover(rng, pick(), pick()) if r < 0.45 else P.mutate(rng, pick())
                if P.size(child) <= 25:
                    children.append(child)
            scored = evaluate(children)
            best = min(archive, key=lambda r: r[0])
            log(f"evolved gen {gen} evals {len(seen)}: best {best[0]:.3f} p95 {best[2]['p95']:.3f} :: {P.to_src(best[1])[:160]}")
    archive.sort(key=lambda r: r[0])
    return archive


def main():
    os.makedirs(OUT, exist_ok=True)
    logf = open(f"{OUT}/search.log", "a")
    def log(msg):
        line = f"{time.strftime('%H:%M:%S')} {msg}"
        print(line, flush=True); logf.write(line + "\n"); logf.flush()
    rng = random.Random(20261128)
    base = tune_baselines(log)
    for name, b in base.items():
        b["dev"] = eval_policy(P.MAKERS[b["maker"]](*b["params"]), DEV)
        log(f"{name} dev p95 {b['dev']['p95']:.3f} mean {b['dev']['mean']:.3f}")
    with mp.Pool(2) as pool:
        evo = run_search("evolved", pool, log, random.Random(1))
        rnd = run_search("random", pool, log, random.Random(2))
    # Finalists: top 5 distinct of each search, judged on DEV.
    def finalists(arch):
        out = []
        for sc, t, s in arch[:5]:
            d = eval_policy(P.compile_tree(t), DEV)
            out.append({"src": P.to_src(t), "tree": t, "train": s, "dev": d, "dev_score": score(d)})
        return sorted(out, key=lambda r: r["dev_score"])
    evo_f, rnd_f = finalists(evo), finalists(rnd)
    best_base = min(base.items(), key=lambda kv: score(kv[1]["dev"]))
    locked = {"locked_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "evolved": evo_f[0], "random_control": rnd_f[0],
              "best_baseline_on_dev": best_base[0], "baselines": base,
              "evals": {"evolved": len(evo), "random": len(rnd)}}
    json.dump(locked, open(f"{OUT}/locked.json", "w"), indent=1, default=list)
    log(f"LOCKED evolved dev p95 {evo_f[0]['dev']['p95']:.3f} :: {evo_f[0]['src']}")
    log(f"random control dev p95 {rnd_f[0]['dev']['p95']:.3f}; best baseline on dev: {best_base[0]} p95 {best_base[1]['dev']['p95']:.3f}")


if __name__ == "__main__":
    main()
