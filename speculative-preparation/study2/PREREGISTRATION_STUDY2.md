# Preregistration, study 2: prepare the first sentence, not the reply

Written November 28, 2026, after measuring Piper timings (results/tts_*.json) and BEFORE any study-2 policy was simulated or run.
Study 1 (../preregistration.md) is finished and its sealed test is spent; nothing here reuses its sealed seeds.

## What changed since study 1

Study 1 rendered each reply piece whole and found "cores only" (don't pre-render the closing piece). Measured on this
laptop's Intel N100 with Piper en_US-lessac-medium, one ONNX thread per worker: a sentence renders at about 0.35x real
time alone, 0.38x with 2 renders at once, 0.52x with 3 at once; P95 real-time factor stays under 0.75 (see
results/tts_*.json; load average on the box was 3.6 to 9.4 from other work, so these are conservative).
Piper produces audio one sentence at a time, so playback can start after the FIRST sentence and the rest can render
while it plays. Hypothesis: on a shared CPU, the latency-critical work is only each likely reply's first sentence.

## Model

Same caller/predictor model and dialogue graphs as study 1 (sim.py), with three changes:
1. Each reply core is two sentences (head, rest); the exit is one sentence. Pieces are shared as in study 1.
2. Render times and audio lengths are drawn from the measured Piper rows for the matching sentence role, at the
   concurrency level equal to the family's worker count (1 worker: solo rows; 2: two-at-once rows; 3: three-at-once rows).
3. Streaming playback: the bridge plays, then each sentence plays as soon as it's ready and the previous one ended.
   Every policy shares the same just-in-time rule: once a caller's turn ends, every missing sentence of the true reply
   is queued earliest-deadline-first (deadline = when it would start playing). Policies only choose speculative work.

Families: A (train/dev; 2 calls, 1 worker, decoy 0.15), S1 (misleading early words, decoy 0.35), S2 (3 calls,
2 workers, longer turns), S3 (4 calls, 3 workers, bigger graphs, shorter turns).

## Metrics (fixed now)

Primary: P95 useful latency = turn end to the first sentence of the core starting to play. Secondary: mean latency;
dead air (every gap inside a reply, including mid-reply stalls); wasted render seconds; total render seconds.

## Policies (all fixed now)

- Reactive (no speculation).
- Whole replies, most likely first (study 1's best hand-written: top-k with k = 6, "prepare everything").
- Cores only (study 1's find): `p * is_core - theta`.
- **First sentence only (hypothesis):** `p * is_head - theta`.
- Evolved: the study 1 genetic programming search (same operators, 1,500 evaluations, same score) rerun with
  `is_head` added to the features, plus a random search control of the same size.
- Oracle (upper bound only).
theta for cores-only and first-sentence-only is tuned on train from {0, 0.03, 0.06, 0.12, 0.2, 0.3}, picked on dev.

## Gate (sealed: S1, S2, S3, seeds 7000 to 7099, never simulated before the single look)

1. First-sentence-only beats BOTH whole-replies and cores-only on P95 by at least 15% in at least 2 of 3 sealed families,
   paired bootstrap 95% interval excluding zero.
2. Its mean dead air is not more than 0.05 s worse than either comparator in any family (mid-reply stalls count).
3. Real CPU check (below) shows the same direction: P95 at least 15% lower than whole-replies.
If the evolved policy beats first-sentence-only on the same terms, that's reported as the result instead.

## Real CPU check (grade A-minus: real compute, synthetic callers)

A wall-clock harness on this N100 runs real Piper renders in worker processes while scripted callers talk on a timer,
using the same predictor model. Policies: whole replies vs first-sentence-only (and reactive for scale). Fixed in
advance: family A, 1 worker, seeds 7500 to 7511 (12 episodes per policy), episodes interleaved by policy so background
load hits both. Same metric definitions, measured from real render completion times.

## Stop rules

One look at the sealed sim families. No new seeds to chase a number. If the gate fails, it's published as failed.

---

## Changes after this point

- **Nov 28, 08:27 (commit time), after train/dev tuning on family A, before any sealed-family or real-CPU result:** on family A dev,
  whole-replies, cores-only and first-sentence-only all have the same P95 (0.952 s, the longest bridge): with real Piper
  speed, 2 calls on 1 worker aren't contended enough for P95 to separate. A real-CPU check on A couldn't test anything,
  so it moves to family S3's settings (4 calls, 3 Piper workers on the 4-core N100, the most contended), seeds 7500 to
  7511, same policies, same 15% threshold. The sealed simulator families and gate 1 are unchanged. A smoke run of the
  harness (seed 1, 3 turns per call, family A) matched the simulator's latencies exactly; that run isn't part of any result.
