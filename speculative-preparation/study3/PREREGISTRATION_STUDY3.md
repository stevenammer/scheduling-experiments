# Preregistration, study 3: calls per box at oracle latency, with a conformal guarantee

Written November 28, 2026, 09:11 (commit time), after study 2's sealed look (gate failed: every speculating policy already sits at the
oracle's P95 at study 2's loads) and BEFORE any study-3 code was run. Study 2's sealed seeds (7000-7099) are spent.

## Why

Study 2 showed latency isn't the scarce thing at those loads on an N100 with Piper; CPU is. So the honest question is
capacity: how many simultaneous calls one box carries before P95 leaves the floor, and whether a principled rule for
"which first sentences to pre-render" buys more calls than "prepare everything".

## The math, and where it's unusual

Split conformal prediction (Vovk et al.; Angelopoulos and Bates' tutorial) gives a distribution-free, finite-sample
guarantee: calibrate a threshold q on n held-out examples, and for a new exchangeable example the prediction set
{acts with belief >= q} contains the true act with probability at least 1 - alpha, however good or bad the predictor is.
The unusual place: using it to decide which reply audio to pre-render on a CPU, so the guarantee becomes "the right
first sentence is in the pre-render set at least 90% of the time", and predictor quality only changes the CPU price.
Known math, new application; no claim of new theory.

Construction (fixed now):
- Nonconformity: the predictor's belief in the true act. Elapsed-time buckets (seconds into the caller's turn):
  [0], (0,0.5], (0.5,1], (1,1.5], (1.5,2], (2,3], (3,inf). Bucket [0] covers the agent-speaking and waiting phases.
- Calibration: family A, seeds 1000-1059 (train). Per bucket, one sample per caller turn (its first tick in the bucket),
  so samples are one per turn. q_k = the floor(alpha*(n_k+1))-th smallest true-act belief (q_k = 0 if that index is 0).
- Policy "conformal(alpha)": priority p + is_head (study 2's evolved ordering) for a piece covering at least one act
  whose belief >= q_k in the current bucket; heads only (rests and exits are just-in-time, as in study 2). Nothing else.
- Coverage claim tested: on sealed data, per bucket, the share of turns whose true act is in the set at their first
  tick in that bucket is >= 1 - alpha - 0.02 (0.02 allows for sampling error on the sealed sample).

## Capacity setup

Study 2's simulator (sim2.py) with S3's graphs and turns, 3 Piper workers with three-at-once timings, and N
simultaneous calls, N in {4, 6, 8, 10, 12, 14}. Call starts are spread evenly over the first 8 seconds.
Policies: whole replies (top-k 6), first-sentence-only (theta 0), conformal(alpha) for alpha in {0.05, 0.1, 0.2}
(primary: 0.1), reactive and oracle for scale.
Capacity of a policy = the largest N where P95 <= oracle P95 at that N + 0.10 s AND mean dead air <= 0.05 s.

## Gate (sealed: seeds 6000-6049 at every N, never simulated before the single look)

1. Conformal(0.1) carries at least 2 more calls than whole replies (capacity), and its 95% bootstrap interval for the
   capacity difference (resampling episodes, recomputing capacity) excludes zero.
2. Coverage holds: the per-bucket sealed coverage claim above, for all three alphas.
3. Conformal(0.1) isn't worse than first-sentence-only on capacity. If first-sentence-only carries more, that's
   reported as the result (the guarantee then costs capacity).
A real-CPU capacity check at the N where the sim says the policies separate is planned as study 3b after this look,
with its own note written before it runs.

## Stop rules

One sealed look. No new alphas, buckets or N after seeing sealed numbers. Failures published as failures.

---

## Changes after this point

- **Nov 28, 09:11 (commit time), before any study-3 code ran:** calibrating on family A violates the guarantee's own assumption,
  because the sealed capacity families use S3's graphs, which are a different distribution (more acts, flatter priors,
  different evidence speed). Primary calibration is now in-distribution: S3-style graphs, seeds 1000-1059 (family "C4";
  graphs and turns don't depend on N). The A-calibrated version is kept as a declared SECONDARY arm, "conformal-shifted(0.1)",
  to measure what happens when exchangeability is broken. Its coverage isn't part of gate 2; it's reported either way.
- Calibration and the coverage check both sample beliefs at elapsed = j * 0.05 s (j >= 1, before the turn ends) plus
  elapsed 0 for bucket [0], the same way, so the claim tested is exactly the one calibrated.
