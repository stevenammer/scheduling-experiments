# Lab notebook: speculative reply preparation on a $150 CPU-only box (Nov 28, 2026)

Fictional public library help line. Synthetic callers, synthetic dialogue graphs, real Piper text-to-speech on the
laptop's Intel N100 (4 cores, no GPU). Every study was preregistered and committed before its look; the git log is
the timeline. Failures stay in.

| Study | Question | Evidence | Verdict |
|---|---|---|---|
| 1 | Can an evolutionary search beat hand-written prep rules? | sim, sealed test | Gate FAILED. Search ≈ random search. *Exploratory:* the search surfaced "cores only" (no slower in any family, 12-51% less waste) |
| 2 | Pre-render only each likely reply's first sentence? | measured Piper + sim + real N100 | Gate FAILED. Every prep rule already at the floor at those loads. *Exploratory:* first-sentence used 9-44% less waste (sim) and 11% less real render CPU |
| 2 | (search) | sim | The locked evolved formula was `p + is_head` (first sentences first), but its training score never beat plain `p`; it won a 26 ms dev tiebreak. Not evidence the search "discovered" anything |
| 3 | Capacity, and a conformal guarantee on the pre-render set | sim, sealed | Capacity gate FAILED (4 calls for every rule, oracle 8). Sealed coverage per bucket: 95% sets 93.0-95.8%, 90% sets 88.3-91.3%, 80% sets 77.3-80.7% (gate failed as written). Turns share a dialogue graph, so the effective sample is about 60 graphs per arm, not about 2,000 turns. Shifted calibration under-covers (84-88%), which is the assumption breaking, measured |
| 4 | Confirm the 6-call "knee" (-29%, found after looking) | fresh sim seeds + real N100 | Sim PASSED (-31%, CI -36 to -27). Real box FAILED: both at the floor. The simulator was wrong |
| 5 | Fix the simulator, lock predictions, then measure 8/10/12 calls on the real box | locked predictions + real N100 | Gate 1 FAILED (5 of 9 cells within 15%). Gate 2 "passed" on 4 episodes per cell, too few to mean much; exploratory intervals all touched zero |
| 6 | Confirm on the real box with 10 episodes per cell | real N100 | H1 and H2 FAILED. N=12 tails dominated by queue collapse on one seed; my own work overlapped the run (logged). First sentence had the lower mean at both N (not gated) |
| 7 | Same question with every reviewer fix (leak-free predictor, continuous metric, retuned baseline, committed scripts, Latin-square order) | sim sealed + real N100 | Sim G1 PASSED: mean extra wait -76/-58/-36/-14% at 6/8/10/12 calls, all intervals below zero. Conformal G3 FAILED by 0.08 points in 1 of 21 cells. Real G2 FAILED: -54% (CI -79 to +9, 12 episodes). Not gated: P95 1.39 vs 1.81 s, P99 1.75 vs 3.84 s, dead air halved; whole replies blew up in 2 of 12 episodes, first sentence in 0 |
| 8 | Powered replication on the real box (30 fresh episodes) plus the blowup hypothesis | real N100 | H1 FAILED and reversed: first sentence +18.7% mean extra wait vs whole (CI -39 to +114). H2 FAILED: blowups 2 (first) vs 3 (whole), p=0.50. My Lean install and code-vs-proof check overlapped early episodes (logged, not excluded). The real-hardware advantage did not replicate; blowups happen under both policies |

## Things learned that aren't in any single gate

- Piper on one N100 core renders a sentence in about 0.8 s for about 2.4 s of audio (RTF 0.35). In the 3-worker real runs
  the median render took 0.77 s, close to solo speed. How many renders were actually running at once wasn't logged, so
  "solo speed with 3 busy" isn't shown. My "three at once" benchmark (RTF 0.52) was slowed by other load on the box, and that
  one bad number made the simulator invent a bottleneck. Measure in situ.
- The latency floor is the bridge ("Got it.", "Let me check."): 0.85-0.95 s. Any prep rule reaches it until the box saturates.
- Conformal sets came close to their target when calibrated in-distribution, and under-covered by a few points when the
  calibration data came from a different kind of conversation (84-88% at a 90% target). Two limits: turns inside one
  conversation aren't exchangeable, and being in the candidate set isn't the same as being rendered in time.
- Contamination I caused: one study 4 episode overlapped a filesystem-wide search I ran. Logged, not excluded, verdict unchanged.

## Known weaknesses (from review 1, a fresh Claude, and review 3, Gemini 2.5 Flash; reviews/)

- The synthetic predictor sharpens with elapsed / TRUE turn length (sim.py:145), so it's always nearly right at the end of a
  turn. Every policy gets the same predictor, so comparisons are fair, but absolute numbers are optimistic.
- P95 useful latency can only take a few values near the floor (the bridge clips are 0.69-0.95 s), so "at the floor" means
  "equals the longest bridge" and bootstrap intervals get degenerate. A continuous "wait beyond the bridge" metric is needed.
- Latency starts at a perfect end of turn: no voice activity detection, speech recognition or network time is included.
- "Whole replies" is top-k with k = 6 from study 1 and was never retuned for 3-piece replies at 6-12 calls.
- Provenance: study 5's predictions.json came from an inline script (not committed); the committed fit_check.json is the
  FIRST fit (benchmark slowdowns), not the solo-speed fit quoted in the prereg; sim5.py's docstring was edited 17 s after
  the predictions were written (the slowdown change came before them). Study 2's search ran on a sim2.py that got a
  behavior-neutral edit mid-run (same dev numbers verified before and after).
- Study 2's real run (about 09:09-10:18) overlapped my study 3 code tests and calibration (seconds of CPU each).
- Study 6's policy order is fixed, not counterbalanced: first-sentence always runs right after whole replies.
All of these are addressed in study 7, preregistered before it runs.
