import copy, sim7, sim2, sim3, policies2 as P2
from sim import belief as leaked_name_check  # noqa: F401


def test_predictor_ignores_true_length_at_every_time():
    ep = sim7.make_episode(1001, 6)
    t = ep.calls[0][0]
    other = copy.copy(t); other.length = t.length * 3 + 1
    for e in (0.0, 0.3, 1.0, 2.0, 5.0):
        assert sim7.belief7(ep.graph, t, e) == sim7.belief7(ep.graph, other, e)


def test_every_predictor_user_is_patched():
    assert sim2.belief is sim7.belief7 and sim3.belief is sim7.belief7


def test_extra_wait_is_latency_minus_bridge_and_nonnegative():
    ep = sim7.make_episode(1002, 4)
    r = sim7.simulate(ep, P2.reactive())
    assert len(r.first_gap) == len(r.latencies) and min(r.first_gap) >= 0
    o = sim7.simulate(ep, P2.oracle(), oracle=True)
    assert sum(o.first_gap) <= sum(r.first_gap)


def test_summary_has_continuous_metric():
    s = sim7.summarize([sim7.simulate(sim7.make_episode(1003, 4), P2.first_sentence_only(0.0))])
    assert {"extra_mean", "extra_p95", "share_wait_over_100ms"} <= set(s)
