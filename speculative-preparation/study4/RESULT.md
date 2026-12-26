# Study 4 result

- Simulator arm (fresh seeds 5000-5199, 6 calls on 3 workers): PASS. First-sentence-only P95 -31.1% (CI -36.2 to -27.4)
  vs whole replies; dead air 0.053 vs 0.128 s.
- Real N100 arm (real Piper, seeds 5500-5511): FAIL. Both policies P95 0.906 s (the longest bridge; the floor).
  Point change 0.0%, CI -6.4 to +98.8%. The simulator predicted 1.502 vs 1.022 s for these same seeds.
- So the knee the simulator showed at 6 calls isn't on the real box. The simulator draws every render from the
  three-renders-at-once timings even when workers sit idle, which overstates contention.
- Contamination, my fault: seed 5508 / first-sentence-only had 14 turns over 1.5 s, 38 s of dead air and MORE real render
  seconds than whole replies (307 vs 267). It ran around 11:00, when I ran a filesystem-wide find while the test was
  running, after saying I'd keep the box quiet. It isn't excluded from the preregistered analysis (there was no exclusion
  rule). Excluding it would not change the verdict: both policies sit at the floor either way.
