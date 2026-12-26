# Reservation Lean model

`theory/lean/Reservation.lean` is a Lean 4.36.0 core-only, finite discrete-time model of the reservation rules.

## Assumptions

- There are `W` indistinguishable worker slots. A state keeps counts of slots running needed work, speculative work, and needed renders queued for a slot.
- A render has a natural-number remaining duration in ticks. Started renders are non-preemptive. A completion only frees its current slot, or immediately replaces it with queued needed work.
- Needed work has priority at each admission boundary. `startSpec` is disabled while needed work is queued.
- Rule `R(m)` admits speculation only when the post-admission state has at least `m` unoccupied slots. The model expresses this as `occupied + 1 <= W - m`.
- For Theorem 2, `speculativeDelay` deliberately means wait attributable to speculative work **after** delay from needed work has been removed. Under non-preemptive priority, no unstarted speculative render can add to that delay. The remaining contribution is the maximum residual duration of the started speculative renders.

This proves a scheduling bound and reservation invariant. It does not model CPU interference, render-duration slowdown, fairness among needed jobs, or continuous wall-clock timing.

## Results

- `reservation_invariant`: in every state reachable from empty under the transition system, speculative renders running are at most `W - m`.
- `blocking_bound`: if every started speculative render has at most `h` ticks left, the extra speculative delay is at most `h`.
- `R1_false`, `R2_false`, and `R3_false` are concrete, kernel-checked counterexamples to the three statement mutations. The file also prints their numerical witnesses with `#eval`.

## Reproduce

```sh
~/.elan/bin/lean theory/lean/Reservation.lean
```

The file prints `#print axioms` for both theorems and each counterexample. They use no added axioms and no `sorry`.
