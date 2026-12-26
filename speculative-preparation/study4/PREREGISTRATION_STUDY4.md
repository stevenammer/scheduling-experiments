# Preregistration, study 4: confirm the knee (6 calls on 3 workers), in simulation and on the real N100

Written November 28, 2026 (see commit time), after study 3's sealed look and BEFORE any study-4 run.

## Why this exists

Study 3's preregistered capacity metric failed for every policy. Looking at its table afterward, at N = 6 calls on
3 workers, first-sentence-only had P95 1.088 s vs 1.537 s for whole replies (-29%) and half the dead air. That was
found after looking, so it's a hypothesis, not a result. This study is the confirmation, on fresh data only.

## Hypothesis

At 6 simultaneous calls on 3 Piper workers (study 3's C6 family), first-sentence-only (theta 0) has a P95 useful
latency at least 15% lower than whole replies (top-k 6), with lower mean dead air.

## Tests (both fixed now)

1. **Simulator, fresh seeds 5000-5199 (200 episodes), C6.** Paired bootstrap over episodes (2000 resamples). Passes if
   the point estimate is <= -15% and the 95% interval's upper end is < 0, and mean dead air is lower.
2. **Real N100, real Piper, C6 settings, seeds 5500-5511 (12 episodes), whole replies vs first-sentence-only,**
   interleaved by episode. Same pass rule. The simulator was pessimistic on real hardware in study 2 (reactive sim
   2.52 s vs real 1.37 s), so the real box may sit closer to the floor; that's what this test finds out.
Both must pass for "confirmed". One passing is reported as exactly that.
Secondary (reported, no gate): conformal(0.1) with study 3's in-distribution thresholds in the simulator arm only.

## Stop rules

One run each. No new seeds, N or policies after seeing a number.
