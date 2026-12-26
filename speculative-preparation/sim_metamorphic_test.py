"""Metamorphic tests for the study 7 simulator (the one behind the passed G1). These don't need to know the right answer:
they check laws any correct simulator must obey.
1. Time scaling: multiply every duration (renders, audio, bridges, turn lengths, call starts, the tick) by 2 and every
   latency and every dead-air value must exactly double.
2. Fresh-process determinism is covered by test_sim*.py; this file adds the scaling law and the regression fixtures
   from theory/check_result.json (counterexample-guided: every refuted mutation stays a permanent test)."""
import copy, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
for p in ("", "study2", "study3", "study5", "study7"):
    sys.path.insert(0, os.path.join(HERE, p))
import sim2, sim3, sim5, sim7, policies2 as P2
from sim import Turn

def scaled_episode(ep, f):
    ep = copy.deepcopy(ep); g = ep.graph
    g.cost = {k: v * f for k, v in g.cost.items()}; g.play = {k: v * f for k, v in g.play.items()}
    g.bridge_play = [b * f for b in g.bridge_play]
    ep.calls = [[Turn(t.state, t.act, t.length * f, t.decoy, t.switch, t.quality, t.gamma) for t in turns] for turns in ep.calls]
    ep.starts = [s * f for s in ep.starts]; ep.fam = dict(ep.fam, turn_med=ep.fam["turn_med"] * f)
    sim5.SOLO = {k: v * f for k, v in BASE_SOLO.items()}
    return ep

BASE_SOLO = dict(sim5.SOLO)

def run(ep, pol, dt):
    old = (sim2.DT, sim5.DT, sim7.sim5.DT if hasattr(sim7.sim5, "DT") else None)
    sim2.DT = sim5.DT = dt
    try:
        return sim7.simulate(ep, pol)
    finally:
        sim2.DT, sim5.DT = old[0], old[1]

def test_time_scaling_doubles_every_latency():
    for seed in (9101, 9102, 9103):
        for pol in (P2.reactive(), P2.top_k(9), P2.first_sentence_only(0.06)):
            ep = sim7.make_episode(seed, 6)
            sim5.SOLO = dict(BASE_SOLO); a = run(copy.deepcopy(ep), pol, 0.05)
            b = run(scaled_episode(ep, 2), pol, 0.10)
            sim5.SOLO = dict(BASE_SOLO)
            assert len(a.latencies) == len(b.latencies)
            for x, y in zip(a.latencies, b.latencies):
                assert abs(2 * x - y) < 1e-6, (seed, x, y)
            for x, y in zip(a.dead_air, b.dead_air):
                assert abs(2 * x - y) < 1e-6, (seed, x, y)

def test_counterexamples_stay_counterexamples():
    sys.path.insert(0, os.path.join(HERE, "theory")); import check
    res = json.load(open(os.path.join(HERE, "theory", "check_result.json")))["results"]
    for name, r in res.items():
        if name.startswith("M"):
            ce = r["counterexample"]; rr = (0,) + tuple(ce["r_2..r_k"]); pp = tuple(ce["p_1..p_k"])
            D = check.simulate(rr, pp)
            assert D == ce["dead_air"], name
            assert not check.mutations[name](rr, pp, D), name     # the mutated claim is still false here
            assert all(f(rr, pp, D) for f in check.claims.values()), name   # the real theorem still holds here
