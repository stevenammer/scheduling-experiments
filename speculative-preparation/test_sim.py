"""Harness checks: deterministic, causal (no peeking), oracle is an upper bound, waste accounting is sane."""
import copy
from sim import make_episode, simulate, summarize, belief, _candidates, _cond_remaining_table
from policies import reactive, top_k, deadline_value, oracle

def test_deterministic():
    a = summarize([simulate(make_episode(1001, "A"), top_k(2))])
    b = summarize([simulate(make_episode(1001, "A"), top_k(2))])
    assert a == b

def test_no_peeking_before_evidence():
    ep = make_episode(1002, "A")
    turn = ep.calls[0][0]
    other = copy.copy(turn); other.act = (turn.act + 1) % ep.graph.n_acts
    assert belief(ep.graph, turn, 0.0) == belief(ep.graph, other, 0.0)
    # features for the next turn while the agent is still speaking don't depend on the true act or length
    tab = _cond_remaining_table(ep.fam["turn_med"], ep.fam["turn_sig"])
    f1 = _candidates(ep, 0, "wait", 0, 0.0, 1.0, 0.0, None, {}, {}, tab, False)
    ep.calls[0][0] = copy.copy(other); ep.calls[0][0].length = 99.0
    f2 = _candidates(ep, 0, "wait", 0, 0.0, 1.0, 0.0, None, {}, {}, tab, False)
    assert f1 == f2

def test_oracle_bounds_and_waste():
    eps = [make_episode(s, "A") for s in range(1010, 1016)]
    o = summarize([simulate(e, oracle(), oracle=True) for e in eps])
    r = summarize([simulate(e, reactive()) for e in eps])
    d = summarize([simulate(e, deadline_value(1.0, 0.1)) for e in eps])
    assert o["p95"] <= d["p95"] + 1e-9 and o["p95"] <= r["p95"]
    assert r["wasted_s"] == 0 and o["wasted_s"] == 0
    assert o["turns"] == r["turns"] == d["turns"]          # every policy answers every turn
    assert abs(r["rendered_s"] - o["rendered_s"]) < 1e-6    # reactive and oracle render exactly what is needed

def test_bridge_is_a_floor():
    eps = [make_episode(s, "A") for s in range(1020, 1023)]
    for e in eps:
        r = simulate(e, oracle(), oracle=True)
        assert min(r.latencies) >= 0.5 - 1e-9
