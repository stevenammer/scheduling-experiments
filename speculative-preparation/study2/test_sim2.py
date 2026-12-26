"""Harness checks for study 2 (run before any tuning)."""
import copy
from sim2 import make_episode, simulate, summarize, playback, _candidates, Graph
from sim import belief, _cond_remaining_table
from policies2 import reactive, top_k, oracle, first_sentence_only


def test_deterministic():
    a = summarize([simulate(make_episode(1001, "A"), first_sentence_only(0.06))])
    assert a == summarize([simulate(make_episode(1001, "A"), first_sentence_only(0.06))])


def test_streaming_playback_hand_case():
    g = Graph(1, 2, [], [], [], [], {}, {"h": 2.0, "r": 2.0, "x": 1.0}, [0.5, 0.5])
    # head ready 1.0s after turn end (bridge covers 0.5): latency 1.0, dead 0.5; rest ready late by 0.5s: +0.5 dead
    lat, dead, end = playback(g, 0.0, 0, ["h", "r", "x"], [1.0, 3.5, 0.0])
    assert abs(lat - 1.0) < 1e-9 and abs(dead - 1.0) < 1e-9 and abs(end - 6.5) < 1e-9


def test_no_peeking():
    ep = make_episode(1002, "A")
    turn = ep.calls[0][0]
    other = copy.copy(turn); other.act = (turn.act + 1) % ep.graph.n_acts
    assert belief(ep.graph, turn, 0.0) == belief(ep.graph, other, 0.0)
    tab = _cond_remaining_table(ep.fam["turn_med"], ep.fam["turn_sig"])
    f1 = _candidates(ep, 0, "wait", 0, 0.0, 1.0, 0.0, None, {}, {}, tab, False)
    ep.calls[0][0] = copy.copy(other); ep.calls[0][0].length = 99.0
    assert f1 == _candidates(ep, 0, "wait", 0, 0.0, 1.0, 0.0, None, {}, {}, tab, False)


def test_oracle_bound_and_accounting():
    for fam in ("A", "S2", "S3"):
        eps = [make_episode(s, fam) for s in range(1010, 1013)]
        o = summarize([simulate(e, oracle(), oracle=True) for e in eps])
        r = summarize([simulate(e, reactive()) for e in eps])
        k = summarize([simulate(e, top_k(6)) for e in eps])
        assert o["p95"] <= r["p95"] and o["p95"] <= k["p95"] + 1e-9
        assert r["wasted_s"] == 0 and o["wasted_s"] == 0
        assert o["turns"] == r["turns"] == k["turns"]
        assert abs(r["rendered_s"] - o["rendered_s"]) < 1e-6
