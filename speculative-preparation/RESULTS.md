# Results: speculative preparation scheduling (Nov 28, 2026)

Simulator only (evidence grade B): fictional library help line, synthetic dialogue graphs, CPU text-to-speech timings loosely anchored to an N100. Not a phone measurement and not a real-call result. Preregistration: `preregistration.md` (committed before the search). Sealed test fingerprints matched before the single evaluation.

## The preregistered gate: FAILED

The evolved formula (locked on dev, 1,500 evaluations) did not beat the best hand-written baseline by 15% in 2 of 3 sealed families, and it did not beat the random-search control with the same budget.

| Sealed family | Best hand-written (top-k) P95 | Evolved P95 | Random control P95 | Oracle P95 |
|---|---|---|---|---|
| T1: misleading early evidence | 1.58 s | 1.23 s (-22%, CI 9 to 36%) | 1.16 s | 0.98 s |
| T2: more capacity, longer turns | 0.99 s | 0.98 s (-0.3%) | 0.98 s | 0.98 s |
| T3: bigger graphs, pricier renders | 2.70 s | 2.57 s (-5%, CI -3 to 12%) | 2.65 s | 0.99 s |

So: no "AI-discovered algorithm" claim. Search beat hand-tuning only where early evidence misleads, and random search did as well there.

## What the search did find: a plain rule

At generation 5 the search found `p * is_core - 0.12`: speculate only on a reply's core, most likely first, and never pre-render the closing piece. The closing piece renders in about 0.7 s while the core plays for about 2 s, so preparing it ahead spends CPU that another caller's core needed. This comparator was declared before the sealed test was opened.

Against the best hand-written baseline ("prepare everything, most likely first"), on the sealed test, paired bootstrap over 100 episodes per family:

| Sealed family | P95 wait | Wasted render CPU | Total render CPU |
|---|---|---|---|
| T1 | -21.3% (CI -34.7 to -12.1) | -32.2% (CI -35.5 to -29.0) | -15.4% |
| T2 | -0.3% (CI -1.1 to 0.0) | -50.8% (CI -53.6 to -48.1) | -30.6% |
| T3 | +0.4% (CI -8.8 to +7.3) | -12.0% (CI -14.5 to -9.4) | -5.2% |

Never measurably slower, always cheaper, and much faster when early words mislead.

Update, December 29, 2026: These are simulator results. The later [claim map](CLAIM_MAP.md) reports that the shared-CPU claim was not established on real hardware.

## Honest limits

- It's an old engineering idea (pipeline the rest of a reply while the first part plays) applied to speculation, rediscovered by the search, now measured. Not a new theorem.
- Simulator assumptions drive it: the core plays longer than the closing piece takes to render. If closings got long or rendering got slow, the rule could flip. Next check: real N100 loopback timings (Gate 4).
- T3 shows the real ceiling: when CPU is scarce, every policy sits far from the oracle (2.6 s vs 1.0 s). There the bottleneck is prediction quality, not scheduling.
- One author built the simulator, the baselines and the search. An independent reviewer should try to break the evaluator before anyone relies on this.

## Reproduce

`python3 search.py` (about 20 minutes, 2 processes), then `python3 evaluate_sealed.py`. Harness checks: `pytest test_sim.py`.
