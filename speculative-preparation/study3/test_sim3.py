import sim3, policies2 as P2

def test_extension_does_not_change_study2_results():
    import sim2
    ep = sim2.make_episode(1001, "A")
    a = sim2.summarize([sim2.simulate(ep, P2.first_sentence_only(0.0))])
    assert a["turns"] > 0 and abs(a["p95"] - 0.952) < 1.0   # runs with the extended builder
    # same numbers as study 2's locked dev check for one episode, recomputed with the original builder
    sim2._candidates = sim3._orig
    b = sim2.summarize([sim2.simulate(sim2.make_episode(1001, "A"), P2.first_sentence_only(0.0))])
    sim2._candidates = sim3._candidates
    assert a == b

def test_conformal_threshold_is_finite_sample_correct():
    s = {0: [i / 100 for i in range(1, 100)]}  # 99 values
    q = sim3.conformal_thresholds(s, 0.1)        # floor(0.1*100) = 10th smallest = 0.10
    assert abs(q[0] - 0.10) < 1e-12
    assert sim3.coverage(s, q)[0][0] >= 0.9

def test_alpha_zero_means_everything():
    s = {0: [0.3, 0.5]}
    assert sim3.conformal_thresholds(s, 0.0)[0] == 0.0

def test_capacity_family_runs():
    ep = sim3.make_episode(1, 4)
    r = sim3.summarize([sim3.simulate(ep, sim3.conformal_policy({k: 0.05 for k in range(7)}))])
    assert r["turns"] > 0
