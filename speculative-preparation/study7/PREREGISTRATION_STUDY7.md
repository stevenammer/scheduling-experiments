# Preregistration, study 7: the same question with the reviewers' fixes

Written November 28, 2026 (see commit time), after reviews 1 and 3 (reviews/) and BEFORE any study-7 number exists.
Procedure only; every number it needs is computed later by committed scripts in this folder, in the order below.

## What changes, and which finding it answers

| Fix | Review finding |
|---|---|
| Predictor evidence grows with elapsed seconds against the family's median turn length, never this turn's true length (sim7.belief7; test_sim7.py checks it at 5 time points) | R1 #1: predictor knew the true length |
| Primary metric is continuous: extra wait beyond the bridge = core start - (turn end + bridge clip), per turn | R1 #2: P95 quantized to bridge clips |
| Whole replies is retuned per load: top-k with k in {1, 2, 3, 4, 6, 9, 12, 99}; first-sentence theta in {0, 0.03, 0.06, 0.12, 0.2}; both tuned per N on train seeds 1000-1029, picked on dev 2000-2029 by mean extra wait | R1 #3: untuned baseline |
| Every number comes from a committed script, run on committed code, outputs committed with the script's commit hash | R1 #4: provenance |
| Real run: policy order rotates per seed (Latin square over 3 policies), renders-running-at-once logged at every render start, nothing else runs on the box (checked with a load sample before each episode) | R1 #5, #7; R3 #4 |
| Conformal: one turn per episode (graphs are drawn per episode, so episodes are exchangeable), 3,000 calibration episodes, 3,000 test episodes; claim stated as set coverage, with "head rendered before it was needed" measured separately | R1 #6; R3 #5.1, #5.2 |

## Steps, in order (each a committed script)

1. `tune7.py`: per N in {6, 8, 10, 12}, tune k and theta on train, pick on dev. Writes results/tuned.json.
2. `sealed7.py`: ONE look at sealed seeds 8000-8199 per N, policies reactive / whole(tuned k) / first(tuned theta) /
   conformal(0.1) / oracle. Paired bootstrap over episodes (2000 resamples) on mean extra wait.
3. `predict7.py`: picks the real-run N = the N in {8, 10, 12} with the largest train-split difference in mean extra
   wait between whole and first (train only), writes the simulator's prediction for the real seeds. Committed before step 4.
4. `rt7.py`: real N100 run at that N, seeds 5800-5811, reactive / whole / first, Latin-square order.
5. `conformal7.py`: calibration on episodes 30000-32999, test on 40000-42999, one random turn per episode.

## Gates

- G1 (sim): at each N in {6, 8, 10, 12}, first-sentence's mean extra wait is lower than whole replies' (both tuned),
  paired 95% interval below zero. Passes if it holds at 3 of 4 N.
- G2 (real): at the chosen N, the same comparison on the real box, interval below zero.
- G3 (conformal): per bucket and alpha in {0.05, 0.1, 0.2}, test coverage >= 1 - alpha - 2 * sqrt(alpha * (1 - alpha) / n)
  (two standard errors; n per bucket is reported).
- Reported without a gate: P95 and P99 of total latency, share of turns waiting over 100 ms, dead air, real render
  seconds, renders running at once, and the simulator's prediction error on the real run.

## Stop rules

One look per step. Nothing tuned after a sealed or real number is seen. Failures are published as failures.

---

## Changes after this point

- Before any step ran: step 5's CALIBRATION runs before step 2, because step 2's conformal(0.1) policy needs its
  thresholds. The coverage TEST (episodes 40000-42999) is unchanged and can run any time. Conformal calibration uses
  C4 episodes (graphs and turns don't depend on N).
