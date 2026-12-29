# Claim map (structured the way the Nov 2026 Riemann Hypothesis proof was: one main claim, reduced to numbered
# sub-claims, each with its own status and evidence)

**Status of C0 after study 8: NOT established on real hardware.** C1-C3 stand (proved/tested); C4 failed to replicate.

**Main claim (C0).** On a shared CPU-only voice box, pre-rendering only the first sentence of each likely reply gives
callers shorter waits than pre-rendering whole replies, at no cost in mid-reply silence.

C0 follows if C1-C5 hold. Each line says how far it has been taken (ladder: proposed < tested < model-checked <
proved < independently checked < field-validated).

| # | Sub-claim | Status | Evidence |
|---|---|---|---|
| C1 | Once a reply's first sentence plays, the rest never stalls iff every prefix renders before the audio ahead of it ends; dead air equals the largest render lead, floored at 0 | **Proved** (Lean 4, standard axioms) and model-checked (2,034,500 cases); mutations refuted | theory/lean/Stream.lean, theory/check_result.json |
| C1a | The code that measures latency in every simulator and real run implements exactly C1's model | **Tested** against the proof: 52,097 replies, 0 disagreements, 4 planted bugs caught | theory/diffcheck/diffcheck_result.json |
| C2 | Real Piper on the N100 satisfies C1's condition with slack when 1-2 renders run at once (30/30 replies, min slack 0.20 s) and starts to fail at 3 (28/30) | **Tested** (measured) | theory/identify_result.json |
| C3 | Therefore pre-rendering beyond the first sentence can't reduce a reply's wait or silence; its only effect is to use shared CPU | **Proved for one reply** (from C1); the shared-CPU step rests on C4 | theory/THEOREM.md, Corollary 3 |
| C4 | On a shared CPU, the extra speculative load of whole replies causes interference and queue blowups that first-sentence-only avoids | **Not supported on real hardware**: sim study 7 passed at 4 loads, but the powered real replication (study 8, 30 episodes) found no difference (+18.7%, CI -39 to +114) and blowups under both policies (2 vs 3). Study 9 (reservation) now tests whether blowups come from a fully loaded CPU regardless of policy | study7/, study8/, study9/, theory/RESERVATION.md |
| C4a | A speculative render delays a waiting reply by at most one render; with rule R(m), at most W-m workers ever run speculation | **Stated**; Lean proofs queued (Codex, Nov 29) | theory/RESERVATION.md |
| C5 | The simulator respects basic laws (time scaling, call relabeling, oracle bound, no peeking) so its comparisons mean something | **Tested** by harness tests; metamorphic suite added Nov 28 (sim_metamorphic_test.py), results pending | test_sim*.py, sim_metamorphic_test.py |

Update, December 29, 2026: The [reservation model](theory/RESERVATION_LEAN.md) proves the invariant and a bound on defined speculative delay. It does not model fairness among needed jobs. The [metamorphic output](results/metamorphic_test.out) records two failures; no passing rerun is shown here.

**Not claimed:** anything about real phone calls, real callers, network or speech-recognition time (latency starts
at a perfect end of turn), other CPUs, other voices, or a new theorem of mathematics. The predictor is synthetic.

**Independently checked so far:** review 1 (fresh Claude), review 3 (Gemini 2.5 Flash). Codex review queued.
