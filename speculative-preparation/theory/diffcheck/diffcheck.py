"""AlphaProof-Code-style check: the real Python playback (study2/sim2.py, used by every simulator and real harness)
must agree with the Lean-proved model (theory/lean: deadAir) on every reply. Then known-style bugs are planted in a copy
of the Python code and the same check must catch each one. Times are integer microseconds, so equality is exact."""
import inspect, json, os, random, subprocess, sys, textwrap, types
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..", "..")
for p in ("", "study2", "study3", "study5", "study7"):
    sys.path.insert(0, os.path.join(ROOT, p))
import sim2

class G:  # minimal stand-in for the graph fields playback reads
    def __init__(self, bridge, play): self.bridge_play = {0: bridge}; self.play = play

def python_inner_dead(fn, end, bridge, plays, ready):
    segs = [f"s{i}" for i in range(len(plays))]
    g = G(bridge, dict(zip(segs, plays)))
    lat, dead, _ = fn(g, end, 0, segs, ready)
    t_free = end + bridge; start0 = max(t_free, ready[0])
    return dead - (start0 - t_free), start0          # dead air inside the reply (the theorem's quantity)

def lean_line(start0, plays, ready):
    # relative to the first sentence's start: sentence j is ready at ready[j]-start0; encode as increments r_j
    rel = [r - start0 for r in ready]; prev = 0; parts = [plays[0]]
    for j in range(1, len(plays)):
        parts += [rel[j] - prev, plays[j]]; prev = rel[j]
    return " ".join(str(int(x)) for x in parts)

def cases(seed, n):
    rng = random.Random(seed)
    for _ in range(n):
        k = rng.randint(2, 6)
        plays = [rng.randint(100_000, 3_000_000) for _ in range(k)]
        end = rng.randint(0, 5_000_000); bridge = rng.randint(500_000, 1_000_000)
        ready = [end + rng.randint(-3_000_000, 6_000_000) for _ in range(k)]
        yield end, bridge, plays, ready

def traces(limit):
    """Real playback inputs captured from simulator runs (study 7 model, N=10, three policies), rounded to microseconds."""
    import sim7, policies2 as P2
    got = []; orig = sim2.playback
    def spy(g, end, act, segs, ready):
        if segs:
            got.append((round(end * 1e6), round(g.bridge_play[act] * 1e6), [round(g.play[s] * 1e6) for s in segs], [round(r * 1e6) for r in ready]))
        return orig(g, end, act, segs, ready)
    sim7.sim5.playback = spy if False else sim7.sim5.playback  # sim7 already wraps playback; spy on the inner function
    sim2.playback = spy; import sim5; sim5.playback = sim7._playback; sim7._orig_playback = spy
    for s in range(7700, 7700 + limit):
        ep = sim7.make_episode(s, 10)
        for f in (P2.reactive(), P2.top_k(9), P2.first_sentence_only(0.06)):
            sim7.simulate(ep, f)
    sim2.playback = orig
    return got

def run_lean(lines):
    lean_dir = os.path.join(HERE, "..", "lean")
    p = subprocess.run([os.path.expanduser("~/.elan/bin/lean"), "--run", "Main.lean"], cwd=lean_dir, input="\n".join(lines) + "\n",
                       capture_output=True, text=True, env={**os.environ, "LEAN_PATH": "."})
    return [int(x) for x in p.stdout.split()]

def check(fn, inputs):
    py, lines = [], []
    for end, bridge, plays, ready in inputs:
        d, start0 = python_inner_dead(fn, end, bridge, plays, ready); py.append(d); lines.append(lean_line(start0, plays, ready))
    ln = run_lean(lines)
    assert len(ln) == len(py), (len(ln), len(py))
    bad = [i for i, (a, b) in enumerate(zip(py, ln)) if a != b]
    return len(py), bad

src = textwrap.dedent(inspect.getsource(sim2.playback))
MUTANTS = {
    "B1 start each sentence when rendered, ignoring the one still playing": src.replace("st = max(t_cur, rd)", "st = rd"),
    "B2 forget earlier gaps (dead = instead of dead +=)": src.replace("dead += st - t_cur", "dead = st - t_cur"),
    "B3 advance the clock from the planned time, not the actual start": src.replace("t_cur = st + g.play[sgm]", "t_cur = t_cur + g.play[sgm]"),
    "B4 off by one: pair each sentence with the next one's ready time": src.replace("zip(segs[1:], ready[1:])", "zip(segs[1:], ready[2:] + ready[-1:])"),
}

if __name__ == "__main__":
    n_random, n_trace_eps = int(sys.argv[1]), int(sys.argv[2])
    inputs = list(cases(4252, n_random)); tr = traces(n_trace_eps) if n_trace_eps else []
    inputs += [(e, b, p, r) for e, b, p, r in tr]
    total, bad = check(sim2.playback, inputs)
    out = {"inputs": total, "from_simulator_traces": len(tr), "random": n_random, "disagreements_real_code": len(bad), "mutants": {}}
    print(f"real Python playback vs Lean model: {total} replies ({len(tr)} from simulator traces), disagreements: {len(bad)}")
    for name, msrc in MUTANTS.items():
        assert msrc != src, name
        ns = {"__builtins__": __builtins__}; exec(msrc, ns)
        _, mbad = check(ns["playback"], inputs)
        out["mutants"][name] = len(mbad)
        print(f"  {'CAUGHT' if mbad else 'MISSED'}  {name}: {len(mbad)} disagreements")
    out["pass"] = len(bad) == 0 and all(v > 0 for v in out["mutants"].values())
    print("PASS" if out["pass"] else "FAIL")
    json.dump(out, open(os.path.join(HERE, "diffcheck_result.json"), "w"), indent=1)
