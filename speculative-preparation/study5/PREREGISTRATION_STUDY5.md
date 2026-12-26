# Preregistration, study 5: predict the real box, then measure it

Written November 28, 2026 (see commit time), before any study-5 real run.

## Why

Study 4's simulator predicted a 31% win at 6 calls that the real N100 didn't show (both policies at the floor).
Two causes found afterward: (1) the simulator drew renders from the three-at-once benchmark, which was slowed by
other load on the box (real renders with 3 workers ran at solo speed, median 0.77 s); (2) that alone is the fit.
sim5.py fixes it (solo render time of the same sentence, no slowdown). Fit check against the two real runs already
seen (results/fit_check output in the commit message): prepare-ahead policies within 0.06 s; reactive still
pessimistic (sim 1.75 vs real 1.37 s at 4 calls). That fit used seen data, so it isn't evidence. This is the test.

## Locked predictions (results/predictions.json, computed before any real run)

Real N100, real Piper, 3 workers, N in {8, 10, 12} calls, policies reactive / whole replies / first-sentence-only,
seeds 5600-5603 (4 episodes per cell), interleaved (seed, then N, then policy).

| N | reactive P95 | whole replies P95 | first-sentence P95 |
|---|---|---|---|
| 8 | 1.813 | 1.045 | 0.906 |
| 10 | 1.732 | 1.039 | 0.906 |
| 12 | 1.707 | 1.368 | 1.366 |

## Gate

1. Prediction accuracy: |sim - real| / real P95 <= 15% in at least 7 of the 9 cells.
2. Direction: where the simulator predicts first-sentence at least 10% below whole replies (N = 8 and 10), the real
   P95 for first-sentence is lower in both.
3. Reported regardless: the real capacity (largest N with P95 <= 1.006 s, the floor + 0.1) for each policy.
Known risk, stated now: the simulator is pessimistic for reactive, so reactive cells may miss gate 1.

## Rules

One run. The box should be quiet: I don't run anything heavy while it runs. Background load is logged per episode.
