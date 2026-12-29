# The meltdown problem: a mechanism, two small theorems, and a prediction

## What the real runs show

Studies 6-8 saw episodes where the mean extra wait jumped (blowups), more often under whole replies. Two facts from
study 7's real log: renders-running-at-once was 3 (all workers busy) at 92% of render starts under whole replies, 88%
under first-sentence-only, and 72% under reactive; and study 2's benchmark showed Piper slowing from about 0.35x real
time alone to about 0.52x with three renders plus background load. Hypothesis (not yet shown): speculation hurts the
reply a caller is waiting on mainly through INTERFERENCE (every worker busy, so every render runs slower), not through
queue order (needed renders already have priority).

## Theorem 2 (blocking bound)

Workers are non-preemptive. A needed render (a caller is waiting for it) always goes ahead of speculative renders that
haven't started. Then a needed render that arrives at time t waits, beyond what it would wait for other needed renders,
at most the longest remaining time among speculative renders running at t: at most h, the longest single render.
(Standard non-preemptive priority argument.)

## Theorem 3 (reservation invariant)

Rule R(m): start a speculative render only if, after it starts, at least m workers are still idle.
Invariant: at every moment, the number of busy workers running speculative renders is at most W - m, so at least m
workers are idle or running needed renders. Consequence (corrected Nov 28 after an outside review): a needed render
starts immediately whenever the number of needed renders already running plus those waiting or arriving together is at
most m. If earlier needed renders already occupy the reserved workers, a new one can still wait (behind them, never
behind speculation once it is queued, but possibly behind a speculative render already running: Theorem 2's bound h).
So speculation never takes the reserved capacity, and the number of renders running at once while
only speculative work is in flight is at most W - m, which caps interference.

## Statement mutations to refute (for the Lean version)

- R1: drop the priority of needed renders: Theorem 2's bound must fail (counterexample: a queue of speculative renders
  ahead of a needed one).
- R2: check the reservation BEFORE counting the new render (off by one): the invariant must fail.
- R3: claim the bound with preemption-free workers but h = the average render instead of the longest: must fail.

## Prediction (study 9, to be preregistered)

First-sentence-only with R(1) (keep one of three workers free of speculation) will show fewer blowups and a lower mean
extra wait than first-sentence-only alone at 10 and 12 calls on the real N100, while the share of fully-loaded render
starts drops. If interference isn't the mechanism, R(1) will cost latency (less speculation) without reducing blowups,
and the hypothesis is refuted.

Update, December 29, 2026: [Study 9](https://github.com/stevenammer/voice-agent-reserve-study/blob/main/study9/CONTINUATION.md) tested the reserve on real hardware. The mechanism gate passed, but caller wait did not improve. The [Lean model](RESERVATION_LEAN.md) proves the reservation invariant and a bound on defined speculative delay, with stated limits.

## Status

| Claim | Status |
|---|---|
| Interference hypothesis | Proposed, supported by two measurements, not tested |
| Theorems 2 and 3 | Stated; Lean proofs queued for Codex (night shift) with the R1-R3 mutations |
| Study 9 prediction | To be preregistered after study 8's verdict |
