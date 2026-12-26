# Why only the first sentence matters: a small theorem, its proof, and where it breaks

Status ladder (from the formal-reasoning handoff): each claim below says how far it has been taken.

## Setting

One reply is a sequence of sentences 1..k. Sentence i takes r_i seconds to render and plays for p_i seconds.
The first sentence is ready and starts playing at time 0. From time 0 a renderer renders sentences 2..k in order,
back to back, so sentence j is ready at R_j = r_2 + ... + r_j. Sentence j would start, with no stall so far, at
P_j = p_1 + ... + p_{j-1}. Playback is gapless when possible: S_1 = 0, S_j = max(S_{j-1} + p_{j-1}, R_j).
Dead air is the total silence inside the reply: D = S_k - P_k.

## Theorem 1 (exact dead air)

D = max(0, max over j in 2..k of (R_j - P_j)).

Proof. Let G_j = S_j - P_j (accumulated gap before sentence j). G_1 = 0 and
G_j = max(S_{j-1} + p_{j-1}, R_j) - P_j = max(G_{j-1}, R_j - P_j), because P_j = P_{j-1} + p_{j-1}.
Unrolling, G_k = max(0, R_2 - P_2, ..., R_k - P_k). D = G_k. ∎ (This is a Lindley-type recursion.)

## Corollary 2 (the condition, both directions)

The reply never stalls (D = 0) if and only if R_j ≤ P_j for every j: every prefix of the remaining sentences
renders no later than the audio ahead of it finishes playing.

## Corollary 3 (why pre-rendering beyond the first sentence is pure cost)

The reply's wait for the caller depends only on when sentence 1 is ready (that's the definition of useful latency).
Under the condition of Corollary 2, rendering sentences 2..k just in time gives zero dead air, so pre-rendering them
can't lower that reply's latency or its dead air. Its only effect is to use shared CPU that another caller's first
sentence might need. On a shared CPU the remainder renders compete with other work, so the condition has to hold with
margin: the slack min_j (P_j - R_j) is how much queueing delay a reply can absorb before it stalls.

## Statement mutation (the Hadwiger check)

If an assumption can be removed and the claim still holds, the claim wasn't encoding what we thought. Each mutation
below must produce a counterexample, found by the bounded checker (theory/check.py):
- M1: drop the condition entirely (claim "never stalls" for all timings).
- M2: "no stall if and only if r_j ≤ p_{j-1} for every j" (per sentence). It's sufficient (the inequalities add up
  to the prefix condition), so the mutation should fail only in the other direction: a reply that never stalls even
  though some sentence renders slower than the one before it plays.
- M3: "no stall if and only if r_2 + ... + r_k ≤ p_1 + ... + p_{k-1}" (totals only). Necessary, not sufficient: should
  fail when an early sentence is slow and later ones catch up.
- M4: claim D = max over j of (R_j - P_j) without the max with 0.
- M5: claim D = sum over j of max(0, R_j - P_j) (adds the gaps instead of taking the largest).

## Status

| Claim | Status |
|---|---|
| Theorem 1, Corollary 2 | **Formally proved** in Lean 4.36.0 (theory/lean/Stream.lean: `deadAir_eq`, `noStall_iff`), from the playback definition alone (`playEnd`: a sentence starts when the previous one has ended and it is rendered). No `sorry`; depends only on Lean's standard axioms (propext, Quot.sound, and Classical.choice for the iff). Independently model-checked by a separate Python checker on all 2,034,500 integer timings up to 5 sentences (theory/check_result.json) |
| The real code matches the proved model | AlphaProof-Code-style differential check (theory/diffcheck/diffcheck.py): the Python `playback` that every simulator and real harness uses agrees with the Lean-proved `deadAir` on 52,097 replies (50,000 random with pre-rendered and late sentences, 2,097 captured from simulator runs), exact to the microsecond, 0 disagreements. Four planted bugs in a copy of the Python code were each caught (48,117 / 38,919 / 3,239 / 18,793 disagreements). The Lean side runs the proved definitions themselves (theory/lean/Main.lean) |
| Mutations M1-M5 | All 5 refuted by concrete counterexamples (check_result.json); M1, M3 and M5 also refuted inside Lean (`M1_false`, `M3_false`, `M5_false`, no axioms). The prefix condition is exactly right: the per-sentence version is too strict, the totals version too loose |
| Corollary 3 | Derived, conditional on the setting; empirical support is studies 2-8 |
| Identification | Real Piper on the N100 (worst measured pass per sentence): condition holds for 30/30 replies rendering alone (slack min 0.20 s, median 1.40 s) and 2 at once (0.22 s, 1.46 s); 28/30 at 3 at once (min -0.74 s, median 0.94 s). So a crowded CPU is exactly where replies start to stall, which matches the blowups seen under whole replies (theory/identify_result.json) |
| Prediction | If the condition fails (a voice that renders slower than real time), the first-sentence advantage should shrink or flip. Untested |

## Reproduce

```sh
python3 theory/check.py 5 4          # bounded exhaustive check plus mutations
python3 theory/identify.py           # real Piper timings vs the condition
cd theory/lean && lean Stream.lean   # Lean 4.36.0, core only, no Mathlib; prints nothing on success
```

## What is NOT proved

The theorem is about one reply with its own renderer for the remaining sentences. On a shared CPU those renders wait
behind other work, so the real-world claim is the identification row: the measured slack (0.20 s minimum, 1.40 s median
rendering alone) is how much queueing a reply can absorb. That bridge from the theorem to the shared-CPU system is
empirical (studies 2-8), not proved. A queueing bound for the shared CPU is the natural next theorem.
