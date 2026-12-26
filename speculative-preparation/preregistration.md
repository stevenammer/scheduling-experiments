# Preregistration: speculative preparation scheduling for a voice agent

Written November 28, 2026, before any policy search was run. Changes after results are recorded at the bottom with a reason; nothing above that line changes.

## Question

A voice agent answers each caller turn with a prepared reply: a short static bridge ("Got it.", pre-rendered, free), then a personalized core and a personalized exit, which must be rendered by text-to-speech for this caller. Rendering runs on a small fixed pool of CPU workers shared by every concurrent call. While a caller is still talking (and while the agent is still speaking its previous reply), the agent can speculatively render pieces of replies it predicts it will need. Pieces are shared: one core or exit can serve several possible caller acts.

Which pieces should the workers render, and when, so callers wait the least?

## Setting

Fictional and neutral: a public library help line (library cards, holds, renewals, hours). Synthetic dialogue graphs, synthetic timing, no real calls, no sales content. Timing scales are loosely anchored to measured CPU text-to-speech on an N100 mini PC (about 0.7 s for a first sentence). This is a simulator result (evidence grade B), not a phone result.

## Fixed resources

Worker count and calls per worker are fixed per scenario family, so every policy has exactly the same CPU. Rendering is not preemptible. The reply the caller needs always gets top priority the moment their turn ends (all policies share this rule); policies only decide speculative work.

## Metrics (defined before results)

- **Primary: P95 useful latency.** From the end of the caller's turn to the start of the personalized core (the bridge covers the first moment but doesn't count as an answer). Over every caller turn in the scenario set.
- Secondary: mean useful latency; dead air (total silence inside the reply); wasted render seconds (rendered and never used); share of turns with no wait beyond the bridge.

## Policies compared

- **B0 Reactive:** no speculation.
- **B1 Top-k:** render whole replies for the k most likely acts, most likely first. k tuned on training data.
- **B2 Value per cost:** coverage probability divided by render cost, with a tuned threshold.
- **B3 Deadline-aware marginal value (strongest hand-written):** coverage probability boosted for calls whose turn is expected to end sooner, with a tuned boost and threshold. Tuned by grid search on training data: this is the best ordinary, non-AI optimizer.
- **Random search:** the same formula space and the same number of evaluations as the evolved search, sampled at random. Control for "any search finds something".
- **Evolved:** genetic programming over priority formulas built from the same features the baselines use. Seed formulas proposed by Claude are labeled as such.
- **Oracle:** knows the true next act and turn end. Upper bound only; never available to an online policy.

## Data splits

- Train: family A, seeds 1000 to 1059. All tuning and search use only this.
- Dev: family A, seeds 2000 to 2059. Used to pick among finalists.
- **Sealed test:** families T1 (more misleading early evidence), T2 (longer caller turns, 3 calls per 2 workers), T3 (different graph sizes and costs), seeds 9000 to 9099 each. Generated and hashed before search; not evaluated on any candidate until one policy is locked.

## Success gate (all must hold on the sealed test)

1. The locked evolved policy beats the best tuned hand-written baseline (B1, B2 or B3, whichever is best on dev) on P95 useful latency by at least 15% in at least 2 of the 3 test families, with a paired bootstrap 95% interval over episodes that excludes zero.
2. It doesn't lose on mean useful latency or dead air by more than 5% in any test family.
3. It beats the random-search control.

If the gate fails, the result is published as a negative result with the numbers. If a simple hand-written rule explains the win, the post says that instead of crediting the search.

## Stop rules

Search budget: at most 1,500 formula evaluations on training data. No re-running with new seeds to chase a better number. One look at the sealed test.

---

## Changes after this point
- **Nov 28, during the search, before any test evaluation:** B1 top-k tuned best at k=6, the edge of its grid. Extended to k = 6 to 12 on train and dev: identical results from k=6 up (it becomes "prepare everything, most likely first"). The grid edge doesn't limit the baseline; B1 = top-k(6) stands. Also noted: B1 beat B3 (my deadline-aware rule) on train and dev, so the strongest hand-written baseline is the simplest one.
- **Nov 28, after locking (results/locked.json), before opening the sealed test:** added one interpretability comparator to the sealed evaluation: "cores only, most likely first" (`p * is_core - 0.12`, found by the evolved search at generation 5). Its job is to tell whether a plain insight explains the evolved policy's win. Added before any sealed-test number was seen; no other change.
