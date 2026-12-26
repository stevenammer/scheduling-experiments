# Review 3: gemini-2.5-flash (Gemini API, free tier), Nov 28 2026

Here is the adversarial review of the research:

## Findings

1.  **Preregistration integrity.**
    *   **Finding 1.1: Preregistration Violation in Study 2 Real-CPU Check**
        *   **Severity:** Major
        *   **Evidence:** `study2/PREREGISTRATION_STUDY2.md` (Change note, Nov 28, 08:27), `git log` commit `09fe0e4`.
        *   **Description:** The family for the real-CPU check in Study 2 was changed from "family A" to "family S3's settings" *after* seeing that policies performed identically on family A in simulated dev data. This is a post-hoc modification of the experimental setup to find a difference, which violates the spirit of preregistration. The goal of the real-CPU check was to confirm the *direction* of the sim results, but by changing the family to a more contended one, the author increased the likelihood of seeing a difference, rather than confirming the original setup.
        *   **Fix:** The real-CPU check should have been run on Family A as originally specified, or the change should have been made *before* any tuning or simulation on Family A was performed. If the original setup truly couldn't differentiate, that should have been reported, and a *new* study proposed for a more contended scenario.

2.  **Evaluator bugs.**
    *   **Finding 2.1: Minor inconsistency in `sim5.py` wasted calculation**
        *   **Severity:** Minor
        *   **Evidence:** `study5/sim5.py` lines 105-107
        *   **Description:** In `sim5.py`, the `res.wasted` calculation at the end of `simulate` uses `spent.get((c, k, sgm), g.cost[sgm])`. However, `g.cost[sgm]` is not defined in `sim5.py`'s `Graph` (it's inherited from `sim2.py` but `sim5.py` overrides the render time calculation). While the `spent` dictionary should ideally contain all rendered costs, if for some reason a segment was in `cache[c]` but not `spent`, it would fall back to `g.cost[sgm]`, which is the *estimated* cost from `sim2.py`'s `make_graph`, not the dynamically calculated `render_time` from `sim5.py`. This could lead to slight inaccuracies in `wasted_s`.
        *   **Fix:** Ensure `spent` is always fully populated for all rendered segments, or remove the `g.cost[sgm]` fallback and raise an error if a `spent` entry is missing, to ensure consistency with the `render_time` logic.

3.  **Statistics.**
    *   **Finding 3.1: Low Statistical Power in Study 5**
        *   **Severity:** Minor
        *   **Evidence:** `study5/PREREGISTRATION_STUDY5.md` ("4 episodes per cell"), `LAB_NOTEBOOK.md` ("What study 5 suggested (4 episodes per cell, so only a hint)"), `study6/PREREGISTRATION_STUDY6.md` ("every exploratory bootstrap interval touched zero").
        *   **Description:** Study 5 uses only 4 episodes per cell, which is explicitly acknowledged by the author as providing "only a hint" and leading to bootstrap intervals that "touched zero", indicating insufficient statistical power to draw firm conclusions. While the author plans Study 6 to address this, Study 5's results should be interpreted with extreme caution due to this limitation.
        *   **Fix:** Explicitly state in the Study 5 results that the findings are preliminary and lack statistical significance due to the small sample size, even if the author's current text implies this.

4.  **Sim vs real.**
    *   **Finding 4.1: Unexplained High Background CPU Load in Real-CPU Experiments**
        *   **Severity:** Major
        *   **Evidence:** `study5/analyze_sweep.py` output (`load` averages consistently 3-4 on a 4-core N100), `study5/PREREGISTRATION_STUDY5.md` ("Background load is logged per episode. I don't run anything heavy on the box while it runs.").
        *   **Description:** The real-CPU experiments (Study 5, and implicitly Study 2 real-CPU) report mean load averages of 3-4 on a 4-core Intel N100. While the author states they do not run heavy tasks, a load average of 3-4 indicates that 3-4 CPU-bound processes are consistently ready to run. This is a high load for a "quiet" machine and suggests significant background activity (e.g., OS services, indexing, telemetry, other system processes) that could be impacting the measured real-time performance of Piper. This background load is a form of contamination that is not fully accounted for or explained, potentially affecting the generalizability and reproducibility of the real-CPU results.
        *   **Fix:** Investigate and document the source of the persistent high background load. If it cannot be eliminated, acknowledge its potential impact on the results and discuss how it might affect the interpretation of the latency and capacity measurements. Ideally, experiments should be run on a machine with a demonstrably low baseline load average (e.g., < 0.5 for a 4-core machine when idle).

5.  **Conformal claims.**
    *   **Finding 5.1: Exchangeability Violation for Correlated Turns within Episodes**
        *   **Severity:** Major
        *   **Evidence:** `study3/PREREGISTRATION_STUDY3.md` ("Per bucket, one sample per caller turn... so samples are one per turn"), `study3/sim3.py` (`calibration_samples` collects individual turns). The dialogue graphs (`sim.py` `make_graph`) explicitly define `nxt[s][a] -> next state`, indicating sequential dependency between turns within an episode.
        *   **Description:** Conformal prediction guarantees rely on the exchangeability of the data points. In this study, calibration and coverage checks are performed on individual "caller turns". However, these turns are part of longer "episodes" and are generated by a dialogue graph where the `next state` depends on the `current state` and `act`. This means turns within an episode are inherently correlated and not exchangeable. The standard conformal guarantee applies to *exchangeable samples*, not to correlated sub-samples from a larger, non-exchangeable unit (the episode). While the author correctly addresses exchangeability for *different families* (in-distribution calibration), the internal correlation *within* an episode for individual turns is a deeper violation of the exchangeability assumption, potentially invalidating the strict coverage guarantee.
        *   **Fix:** Acknowledge that turns within an episode are correlated and thus not strictly exchangeable, which may weaken the theoretical coverage guarantee. Discuss the implications of this for the practical interpretation of the coverage results. A more rigorous approach would be to treat entire episodes as the exchangeable units, but this would significantly reduce the number of samples for calibration and testing.
    *   **Finding 5.2: Conformal Coverage Claim Misinterpretation**
        *   **Severity:** Major
        *   **Evidence:** `study3/PREREGISTRATION_STUDY3.md` ("the guarantee becomes "the right first sentence is in the pre-render set at least 90% of the time"", vs. "the share of turns whose true act is in the set... is >= 1 - alpha - 0.02").
        *   **Description:** The preregistration states that the conformal guarantee "becomes 'the right first sentence is in the pre-render set at least 90% of the time'". However, the actual coverage claim tested is that "the share of turns whose true act is in the set at their first tick in that bucket is >= 1 - alpha - 0.02". This is a subtle but critical distinction. The conformal guarantee ensures that the *true next act* is *included in the set of acts* that the policy *considers* for pre-rendering. It does *not* guarantee that the corresponding "first sentence" is *actually pre-rendered* or that it *finishes rendering in time* to be useful. The policy still has to *decide* to render it, and the system needs to have the *capacity* to render it. The phrasing in the preregistration overstates the direct implication of the conformal guarantee for the *actual pre-rendering outcome*.
        *   **Fix:** Rephrase the claim to accurately reflect what the conformal guarantee provides: "the true next act is included in the set of acts considered for pre-rendering with probability at least 1 - alpha". Clarify that actual pre-rendering success depends on policy decisions and system capacity.

6.  **Overclaiming.**
    *   **Finding 6.1: Overclaiming in Lab Notebook Title**
        *   **Severity:** Minor
        *   **Evidence:** `LAB_NOTEBOOK.md`, line 1
        *   **Description:** The title "Lab notebook: what a $150 CPU-only box can do for a voice agent" implies a universally positive outcome, which is not fully supported by the mixed results (multiple gate failures, simulator inaccuracies, high background load).
        *   **Fix:** Change to a more neutral title, e.g., "Lab notebook: performance of a $150 CPU-only box for a voice agent".
    *   **Finding 6.2: Overclaiming in Lab Notebook Gate Verdicts**
        *   **Severity:** Minor
        *   **Evidence:** `LAB_NOTEBOOK.md`, lines 8, 10
        *   **Description:** For Study 1 and Study 2, positive exploratory findings ("Surfaced 'cores only'", "First-sentence: same latency, 9-44% less waste (sim), 11% less real CPU") are presented immediately after "Gate FAILED" in the "Verdict" column. While these are valid findings, their placement directly under a "FAILED" verdict can soften the impact of the failure and overstate the success of the preregistered gate.
        *   **Fix:** Separate exploratory findings from the preregistered gate verdict. For example, for Study 1: "Gate FAILED. Search ≈ random search. *Exploratory finding: 'cores only' rule never slower, 12-51% less waste.*"
    *   **Finding 6.3: Overclaiming Conformal Prediction Success**
        *   **Severity:** Major
        *   **Evidence:** `LAB_NOTEBOOK.md`, line 16 ("Conformal prediction works as advertised when calibrated on the same kind of conversations, and quietly breaks when it isn't. That's the practical lesson: the guarantee is only as good as the calibration set.")
        *   **Description:** This statement is a strong claim about conformal prediction "working as advertised". However, Study 3's gate 2 (coverage) *failed narrowly* for alpha 0.2 (0.773 < 0.78), and the "shifted calibration" (which is explicitly designed to show assumption breaking) under-covered significantly (84-88%). Furthermore, Finding 5.1 identifies a fundamental exchangeability violation due to correlated turns within episodes, which could invalidate the strict guarantee even for in-distribution calibration. The statement oversimplifies the conditions under which the guarantee holds and downplays the observed failures.
        *   **Fix:** Rephrase to reflect the nuances and limitations: "Conformal prediction's coverage can hold when calibrated on data that strictly satisfies exchangeability assumptions and comes from the same distribution. However, violations of these assumptions (e.g., shifted calibration, or correlated samples within episodes) can lead to a breakdown of the coverage guarantee, as observed in Study 3."
    *   **Finding 6.4: Overclaiming "Much Faster" in `RESULTS.md`**
        *   **Severity:** Minor
        *   **Evidence:** `RESULTS.md`, line 24 ("Never measurably slower, always cheaper, and much faster when early words mislead.")
        *   **Description:** The claim that the "cores only" rule is "much faster when early words mislead" is an overstatement. While it showed a -21.3% P95 improvement in T1 (misleading early evidence), it showed only -0.3% in T2 and +0.4% in T3. "Much faster" does not apply generally across all scenarios where early words might mislead (T1 is the only family specifically designed for "misleading early evidence" with `decoy=0.35`).
        *   **Fix:** Change to: "Never measurably slower, always cheaper, and significantly faster in some scenarios, particularly when early evidence is misleading (e.g., T1 family)."

7.  **Prior art.**
    *   **Finding 7.1: Prior Art for "Pre-render First Sentence, Stream Rest"**
        *   **Severity:** Minor
        *   **Evidence:** `LAB_NOTEBOOK.md` (Study 2 findings), `RESULTS.md` ("It's an old engineering idea (pipeline the rest of a reply while the first part plays) applied to speculation, rediscovered by the search, now measured. Not a new theorem.")
        *   **Description:** The author correctly identifies that "pre-render the first sentence, stream the rest" is an "old engineering idea" (pipelining). This concept is widely known as "progressive rendering," "streaming content delivery," or "critical path rendering" in various domains (web, media, games). While its application to speculative rendering in a voice agent is specific, the core idea is not novel.
        *   **Fix:** Explicitly name "progressive rendering" or "streaming content delivery" as prior art for the general concept. The author's current acknowledgment is good, but naming the general concept would be more precise.

---

Would I let this be posted? **only with these changes**