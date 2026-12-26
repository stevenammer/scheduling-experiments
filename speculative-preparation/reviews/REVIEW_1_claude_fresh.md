# Adversarial review 1 (Claude, fresh context), Nov 28 2026

Scope: studies 1-5 in full, study 6 preregistration and script only. Read-only. I ran no simulations, tests or Python;
everything below comes from reading code, results JSON, `git log --stat`, `git show` and file mtimes. Where a number would
need a rerun to confirm, I say so. I found no LinkedIn draft in the repo, so the overclaim items quote LAB_NOTEBOOK.md,
RESULTS.md, the preregistrations and the commit messages.

## Findings

1. **Major. The synthetic predictor sees the true turn length and is always right by the end of the turn.**
   Evidence: `sim.py:145-146` computes `frac = elapsed / turn.length` from the hidden true length. The belief then ramps
   to `w = quality * frac**gamma` with quality >= 0.5 (`FAMILIES`, `quality=(0.5|0.55, 1.0)`), and the decoy always switches to the truth by
   frac <= 0.8 (`sim.py:130`). So the true act always gets >= 0.5 + prior mass at the end of the turn, and the argmax
   is always correct by then. How fast `p`, `pmax` and `ent` move tells a policy how close the true turn end is. Every
   later study imports this `belief()` (`study2/sim2.py:17`, `study3/sim3.py:8`). The "real" harness uses it too
   (`study2/rt_harness.py:97` -> `sim2._candidates`). The "no peeking" tests only check elapsed = 0, which is the one
   point where nothing leaks (`test_sim.py:8-18`, `study2/test_sim2.py:19-27`).
   Why it matters: the absolute benefit of speculating, the waste numbers and the late-bucket conformal thresholds all
   rest on an optimistic predictor. Relative comparisons between two speculating policies are less affected, but
   nothing here measures how much less.
   Smallest fix: in any write-up, say "synthetic callers and a synthetic intent predictor that is always right by the end
   of the turn; real CPU only for the renders." For future work, drive evidence by absolute seconds, give it a nonzero
   end-of-turn error rate, and add a test that features at elapsed > 0 don't change when `turn.length` changes.

2. **Major. The primary metric can only land on one of 5 bridge-clip lengths, and latency starts at a perfect endpoint.**
   Evidence: there are 5 bridges in `study2/replies.json` (10 bridge rows over 2 passes in `tts_solo.json`). Every policy
   "at the floor" has a P95 equal to the longest bridge, identical to 15 digits (`study2/results/sealed2.json:42,51,60,69,78,87`:
   0.9520181405895727). Per-episode P95s in `realcpu_s3.out` and `real_arm.out` take only the values 0.789 / 0.824 /
   0.836 / 0.848 / 0.906. That makes the bootstrap intervals degenerate: [-6.4%, 0.0] in
   `study2/results/realcpu_analysis.json` and [-6.4%, +98.8%] in `study4/results/real_analysis.json`. Latency is
   counted from the scripted end of speech (`sim.py:195`, `rt_harness.py:61`), with no VAD endpointing, ASR
   finalization, telephony or playback buffer.
   Smallest fix: report P95 of the wait beyond the bridge, `max(0, core_start - bridge_end)`, and the share of turns with
   any such wait, next to the current P95. State plainly that "floor" means "the core was ready before a ~0.9 s filler
   ended" and that endpointing and network latency aren't included.

3. **Major. From study 2 on, the "whole replies" baseline is an untuned leftover.**
   Evidence: top-k(6) was tuned in study 1, where a reply had 2 pieces. It was then frozen (`study2/search2.py:18`,
   `PREREGISTRATION_STUDY2.md:36`) and reused with 3-piece replies, 10 acts and 6-12 calls (`study4/real_arm.py:64`,
   `study5/real_sweep.py:11`, `study6/real6.py:44`). It scores `p + 1` for any piece of rank < 6, so it keeps speculating
   on every live call and never stops. Commit 351639d and study 6's H2 say "at 12 calls whole replies is worse than no
   prep". That's a finding about k = 6 at a load it was never tuned for, not about preparing whole replies.
   Smallest fix: call it "top-6 pieces, tuned in study 1, not retuned." Drop "worse than preparing nothing" unless a
   whole-reply policy tuned at that N (k or a threshold, on train sims) is also worse.

4. **Major. Study 5's "locked predictions" and its fit claim have broken provenance.**
   Evidence: nothing in the repo writes `study5/results/predictions.json` (only `analyze_sweep.py:2` reads it). The
   committed `sim5.py` (mtime 11:17:07.97) was edited 17 s after `predictions.json` (11:16:50) and 89 s after
   `fit_check.json` (11:15:38). The committed `fit_check.json` contradicts the prereg sentence it supposedly backs up
   (`PREREGISTRATION_STUDY5.md:10-12`, "prepare-ahead policies within 0.06 s; reactive 1.75 vs 1.37"). It shows C6
   whole replies sim 1.873 vs real 0.906, C6 first-sentence 1.305 vs 0.906, and S3 reactive 2.158 vs 1.374. That file
   is a stale run from before the fit. The post-fit output that the prereg cites "in the commit message" isn't there
   (b5a484f's message has the summary only).
   Smallest fix: after study 6, commit a `predict5.py` and rerun it plus `fit_check.py` on the committed `sim5.py`. Show
   that `predictions.json` reproduces exactly, and commit the real fit output. If it doesn't reproduce, say so in the
   notebook.

5. **Major. Study 2's tuning and search ran on a simulator that was never committed.**
   Evidence: `study2/results/search2.log` starts at 08:24:42. `sim2.py` mtime is 08:25:27, so it was edited while the
   search was running, and it was first committed at 09fe0e4 (08:27:12). The running process had already loaded the
   earlier version. So `locked2.json` (the thetas and the evolved lock) may come from different code than the committed
   `sim2.py` that the sealed evaluation (09:08) and every later study used. The edit was probably the `text` field for
   the harness and harmless, but nothing shows that.
   Smallest fix: rerun the theta-tuning part of `search2.py` (a few seconds) on the committed code and confirm that
   `locked2.json`'s `fixed` and `fixed_dev` match.

6. **Major. Contamination on the real box can't be ruled out, and the load log can't detect it.**
   Evidence: summing the wall times in `study2/results/realcpu_s3.out` gives 4,163 s. It ended at 10:18:33, so it
   started around 09:09. That overlaps the author's study-3 pytest run (`.pytest_cache` 09:12:00), the calibration run
   (`calibration.json` 09:12:15) and, probably, the study-3 sealed simulation (`sealed3.json` written 10:23:39, start
   time not logged). Load is sampled once per episode as a 1-minute average, so it mostly reflects the harness's own
   previous episode. In study 2, reactive, the policy with the least work, shows load 3.57 vs 2.80 for whole replies
   (`realcpu_analysis.json`). In study 5, the first-sentence cells show 4.29 / 4.44 vs 3.39 / 3.26 for whole replies
   (`sweep_analysis.json`). That tracks which policy ran just before, not outside load. The notebook discloses only the
   study-4 `find` (LAB_NOTEBOOK.md:24).
   Smallest fix: disclose the possible study-2 overlap. Treat the study-2 real numbers, and the study-5 fit built on
   them, as possibly contaminated. For future runs, log per-render RTF and CPU used by processes outside the harness
   (from `/proc`) per episode.

7. **Major. "With 3 workers busy, real renders still ran at solo speed" isn't supported.**
   Evidence: LAB_NOTEBOOK.md:18-20, `PREREGISTRATION_STUDY5.md:9`, `sim5.py:18`. The harness records render durations
   only, not how many renders were running at once (`rt_harness.py:31,51`). Study 4's `real_arm.py` doesn't save
   renders at all. At 4 calls, workers are often idle. Study 5's own miss points the other way: real N=10
   first-sentence 1.256 vs predicted 0.906, and whole replies 1.446 vs 1.039, which fits contention slowdown at higher
   load. `SLOW = {1: 1.0, 2: 1.0, 3: 1.0}` turns the "busy-aware" simulator into a solo-time simulator.
   Smallest fix: drop the sentence. Log concurrency per render and fit RTF against concurrency before the next
   simulator.

8. **Major. The conformal claims are stated more strongly than the design supports.**
   (a) Exchangeability unit. Calibration takes one sample per turn per bucket (`study3/sim3.py:58-72`), but the roughly
   30-40 turns in an episode share one graph, and turns within a call are Markov-dependent. The effective sample is
   about 60 graphs, not about 2,000 turns, so the 0.02 slack (`PREREGISTRATION_STUDY3.md:28-29`) has no basis. Sealed
   coverage (`study3/results/sealed3.json`) is below nominal in several cells: alpha 0.05 bucket 0 = 0.930 (n = 1,749,
   about 4 iid standard errors under 0.95), alpha 0.1 bucket 6 = 0.883, alpha 0.2 bucket 6 = 0.773.
   (b) Wrong numbers in the notebook. "90% sets held 88-96%" (LAB_NOTEBOOK.md:12) is wrong: the 90% sets held
   88.3-91.3%, and 93-96% was the 95% sets. "Conformal prediction works as advertised when calibrated on the same kind of
   conversations" (line 22) overclaims, since one of three alphas failed its own gate and two others sat at or under
   nominal in some buckets.
   (c) Set membership isn't "pre-rendered". The guarantee covers the set at one instant, the first tick in a bucket. The
   policy decides at every tick, and being in the set doesn't mean the head was rendered in time (workers may be busy;
   a render takes about 0.8 s). `PREREGISTRATION_STUDY3.md:17-18` ("the right first sentence is in the pre-render set at
   least 90% of the time") must not become "pre-rendered 90% of the time".
   (d) The coverage is marginal over states and acts. Rare acts can be under-covered.
   Smallest fix: use the episode as the exchangeable unit (one sample per episode per bucket, or a two-layer
   hierarchical conformal method, Dunn, Wasserman & Ramdas 2022). Report cluster-bootstrap intervals for coverage.
   Measure directly the share of turns whose true head finished rendering before the bridge ended.

9. **Major (overclaim). "The search ... independently converged on `p + is_head`" (LAB_NOTEBOOK.md:11).**
   Evidence: the best training score stayed at 1.133 from generation 1 to the end, and the best formula was plain
   `f["p"]` (`study2/results/search2.log`; the last 133 progress lines all end in `f["p"]`). By the search's own
   size-penalized objective, `p` beat `p + is_head` on train (mean 0.7171 vs 0.7057 gives 1.1333 vs 1.1344). `p + is_head`
   won a dev tiebreak on a 26 ms mean difference, with P95 identical at the floor (`locked2.json:65-109`). It also isn't
   "first sentences only". It gives every piece a positive score and wasted the most render time of any policy
   (`sealed2.json` S1: 4,373 s vs 2,551 for first-sentence and 3,658 for whole replies).
   Smallest fix: "At these loads the search found nothing (everything tied at the floor). A dev tiebreak picked
   `p + is_head`."

10. **Major (stats). Study 5's 4 episodes per cell can't carry "gate 2 PASSED" or "capacity 0".**
    Evidence: at N=8 and N=10, two of the four episodes tie at the floor (`study5/results/real_sweep.out`), so the
    "direction" call rests on 2 episodes per N, with no interval (`analyze_sweep.py:51`). At N=12, seed 5603 goes the
    other way (whole 0.836 vs first 1.098). Commit 351639d says "gate 2 PASSED" and "at 12 calls whole replies is worse
    than no prep". The study 6 prereg admits that "every exploratory bootstrap interval touched zero", but that
    bootstrap isn't in the repo. `real_capacity.whole_replies = 0` only means "below 8 among {8, 10, 12}". Whole replies
    sat at the floor at 4 and 6 calls.
    Smallest fix: call study 5 a hint, as study 6 does. Commit the exploratory bootstrap. Report capacity as
    "< 8 (not tested below 8)".

11. **Minor (study 6 design, can't change now). A fixed policy order isn't counterbalancing.**
    Evidence: `study6/real6.py:52-57` and `PREREGISTRATION_STUDY6.md:20-21` ("so background load hits all policies
    alike"). First-sentence always runs right after whole replies, the heaviest policy, so thermal state and load carry
    over onto it. This probably biases H1 against first-sentence (conservative). For H2 the direction is unclear. A
    percentile bootstrap of a pooled tail quantile over 10 clusters also tends to under-cover.
    Smallest fix: when reporting, add a per-episode sign test and per-position check. Rotate order per seed
    (preregistered) next time.

12. **Minor. Study 1's "Sealed test fingerprints matched" can't be checked.**
    Evidence: `RESULTS.md:3`. No file in the repo computes or checks a sha256 (grep `sha256|hashlib|manifest` over *.py
    finds nothing), and `evaluate_sealed.py` never reads `sealed-test-manifest.json`. The risk is low because `sim.py`
    hasn't changed since e6d4791.
    Smallest fix: commit the hashing script and show it reproduces the manifest, or delete the sentence.

13. **Minor. Change-note clock times were invented, then corrected after a sealed look.**
    Evidence: in 9e6f065, notes stamped 08:30, 09:30 and 09:40 were committed at 08:27 and 09:11, up to 29 minutes in
    the future. The study 2 prereg was edited at 09:13, after study 2's sealed look at 09:09. The diff confirms only the
    times changed.
    Smallest fix: cite commit hashes, never hand-written times.

14. **Minor. Study 1 evaluator and text slips.**
    Evidence: the prereg's gate 2 includes dead air (`preregistration.md:43`), but the code checks only the mean
    (`evaluate_sealed.py:54`). Gate 3 uses `<=`, so ties pass (`:55`). `RESULTS.md:34` cites a "Gate 4" that doesn't
    exist. RESULTS.md:19 and the prereg note say cores-only was found "at generation 5"; `results/search.log` shows it
    became best at generation 3. No script in the repo produces `results/cores_only_vs_topk.json`. The gate failed
    anyway, so the verdict stands.
    Smallest fix: commit the script and correct the text.

15. **Minor. Policies can see calls that haven't arrived yet.**
    Evidence: candidates are built for calls in the "wait" phase (`sim.py:281-282`, `study2/sim2.py:233-234`). The
    system knows a call will connect, and when. This helps every speculating policy against reactive equally.
    Smallest fix: disclose it, or drop wait-phase candidates.

16. **Minor. "Real" means real compute and virtual playback.**
    Evidence: no audio is played. The timeline is rebuilt from completion stamps (`rt_harness.py:73-74`). Waste on the
    real box uses simulated costs (`rt_harness.py:113`, field `wasted_est_s`). The state machine is copied, not imported,
    from `sim2.py`. It matches today, but any drift wouldn't be caught.
    Smallest fix: say "real CPU renders, simulated callers and playback timeline."

17. **Minor. The notebook is stale or contradicted in places.**
    Evidence: the study 5 row says "running", but 351639d recorded gate 1 FAILED (LAB_NOTEBOOK.md:14). "Any prep rule
    reaches it until the box saturates" (line 21) is contradicted by real N=8 whole replies at 1.103 s. The study 2 note
    moving the real check to S3 after seeing the dev floors (`PREREGISTRATION_STUDY2.md:67-72`) is disclosed and came
    before any result, so it's acceptable.
    Smallest fix: update the rows.

18. **Minor (prior art; I'm not certain of the exact literature).**
    Sentence-by-sentence streaming TTS, "time to first audio" as the latency metric, and filler or bridge phrases are
    standard practice in voice-agent stacks (Pipecat, LiveKit Agents, Vocode). Starting work before the caller finishes
    sits in incremental dialogue processing (Schlangen & Skantze 2009/2011) and continuous turn-taking prediction
    (Skantze 2017). Prefetching above a probability threshold is classic web and CPU prefetching (for example,
    Padmanabhan & Mogul 1996). For conformal sets used to make decisions, see risk-controlling prediction sets (Bates et
    al. 2021) and conformal risk control (Angelopoulos et al. 2022). I don't know of a paper that uses conformal sets to
    choose which TTS audio to pre-render, but I'm not sure there isn't one. "Known math, new application" (PREREG3:19)
    is the right framing. "Cores only" / first-sentence-first is pipelining, as RESULTS.md:33 already says.

## Checks that came out clean

- The sealed seed ranges (9000-9099, 7000-7099, 6000-6049) appear only in their single evaluators. No collisions across
  families in the RNG seeding (7919 and 131 are coprime, so the family offsets can't line up).
- Bootstraps resample episodes, not turns, everywhere. P95 uses the same formula everywhere.
- Every policy answers the same number of turns, so a reply is never silently skipped (411 / 640 turns per policy). The
  reactive just-in-time queue is shared by all policies. Dead air includes stalls inside a reply.
- Study 4's knee was found after looking and then tested on fresh seeds; the real arm failed and that's reported.

## Would I let this be posted? Only with these changes

1. Frame it honestly: synthetic callers and a synthetic predictor that is always right by the end of the turn; real CPU
   renders with a virtual playback timeline; latency measured from a perfect endpoint; "floor" = the ~0.9 s bridge
   clip. Add the "wait beyond the bridge" metric (findings 1, 2, 16).
2. Remove or correct the overclaims: search "converged" (9); conformal "as advertised" and "88-96%" (8); renders "ran at
   solo speed" (7); "whole replies worse than nothing" and "capacity 0" from an untuned top-6 baseline with 4 episodes
   (3, 10). Post the real-box result only after study 6 lands, and include the order caveat (11).
3. Fix provenance before citing studies 2 and 5: commit the scripts behind `predictions.json`, the fit check and
   `cores_only_vs_topk.json`, and show they reproduce on committed code. Rerun the study 2 theta tuning on the committed
   `sim2.py`. Disclose the possible overlap of the study 2 real run with the study 3 runs (4, 5, 6, 14).
