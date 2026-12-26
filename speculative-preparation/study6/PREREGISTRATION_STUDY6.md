# Preregistration, study 6: confirm on the real N100 with enough episodes

Written November 28, 2026 (see commit time), after study 5's real sweep and before any study-6 run.

## What study 5 suggested (4 episodes per cell, so only a hint)

On the real box with 3 Piper workers, first-sentence-only had lower P95 than whole replies at 8, 10 and 12 calls
(-18%, -13%, -26%), but every exploratory bootstrap interval touched zero. At 12 calls whole replies (1.65 s) was worse
than no preparation at all (1.56 s).

## Hypotheses

H1. At 10 and at 12 simultaneous calls, first-sentence-only has lower P95 useful latency than whole replies.
H2. At 12 calls, whole replies has higher P95 than reactive (preparing everything is worse than preparing nothing).

## Design (fixed now)

Real N100, real Piper en_US-lessac-medium, 3 one-thread workers, study 3/4/5 harness and conversation model.
Fresh seeds 5700-5709 (10 episodes per cell). Cells: N=10 {whole replies, first-sentence-only};
N=12 {reactive, whole replies, first-sentence-only}. Order: for each seed, N=10 then N=12, policies in the order listed,
so background load hits all policies alike. Load average logged per episode. I don't run anything heavy on the box
while it runs; anything that does run is logged here afterward.

## Pass rules

- H1 passes at an N if the paired bootstrap (2000 resamples of episodes) 95% interval for the relative P95 change
  (first vs whole) lies entirely below zero. Both N must pass for "H1 confirmed". The size is reported either way.
- H2 passes if the interval for (whole vs reactive) at N=12 lies entirely above zero.
- Secondary, no gate: mean dead air and real render seconds per policy.

## Stop rules

One run. No added seeds or cells after seeing numbers. If an episode crashes, it's reported, not rerun.
