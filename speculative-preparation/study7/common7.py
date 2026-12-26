import json, os, random, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sim7  # noqa: E402  (installs the leak-free predictor everywhere)
import policies2 as P2  # noqa: E402

KS = (1, 2, 3, 4, 6, 9, 12, 99)
THETAS = (0.0, 0.03, 0.06, 0.12, 0.2)
NS = (6, 8, 10, 12)


def commit():
    return subprocess.run(["git", "-C", HERE, "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()


def dirty():
    return bool(subprocess.run(["git", "-C", HERE, "status", "--porcelain", "--", "."], capture_output=True, text=True).stdout.strip())


def run(N, seeds, fn, oracle=False):
    return [sim7.simulate(sim7.make_episode(s, N), fn, oracle=oracle) for s in seeds]


def extra_mean(rs, idx=None):
    idx = range(len(rs)) if idx is None else idx
    xs = [x for i in idx for x in rs[i].first_gap]
    return sum(xs) / len(xs)


def paired(ra, rb, rng, stat=extra_mean, B=2000):
    """Relative change of b vs a, resampling episodes."""
    n = len(ra); a0 = stat(ra); pt = (stat(rb) - a0) / a0 if a0 else 0.0
    ds = []
    for _ in range(B):
        idx = [rng.randrange(n) for _ in range(n)]
        a = stat(ra, idx); ds.append((stat(rb, idx) - a) / a if a else 0.0)
    ds.sort()
    return {"point": pt, "ci95": [ds[int(0.025 * B)], ds[int(0.975 * B) - 1]]}


def save(name, obj):
    obj = {"script_commit": commit(), "tree_dirty": dirty(), **obj}
    json.dump(obj, open(os.path.join(HERE, "results", name), "w"), indent=1)
