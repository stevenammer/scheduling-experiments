# Adversarial review brief

You're an independent reviewer whose job is to break this research before anyone publishes it. Assume the author
(an AI agent working for the repo owner) wanted a positive result and may have fooled itself. You win by finding a
real flaw, not by being polite. Repo: this directory. Read LAB_NOTEBOOK.md, then each study's PREREGISTRATION and code.

Attack at least these:
1. **Preregistration integrity.** Use `git log --stat` and commit times. Was anything that decides a verdict (metric,
   threshold, policy, seed set, exclusion) changed after a result it depends on could have been seen? Check every
   "change note". Check whether sealed seeds were ever simulated before their single look (grep the code and history).
2. **Evaluator bugs.** Can a policy see the future (true act, true turn length) through any feature? Is latency
   measured from the right instant? Is dead air counted inside replies? Does "reactive" do the same just-in-time work
   every policy gets? Could P95 at the floor hide a bug (e.g. a reply never being waited for)? Write a hand-computable
   case if needed.
3. **Statistics.** Are bootstrap intervals resampling the right unit (episodes, not turns)? Is P95 computed
   consistently? Is "4 episodes per cell" in study 5 enough to say anything? Are multiple comparisons inflating wins?
4. **Sim vs real.** Does rt_harness.py really run the same logic as the simulator? Are the real numbers contaminated
   (background load, the author's own processes)? Is the fit in study 5 circular?
5. **Conformal claims.** Is the coverage guarantee stated correctly (marginal, exchangeability, one sample per turn per
   bucket)? Do correlated turns within an episode break it? Is "the right first sentence is pre-rendered 90% of the time"
   actually implied by set coverage (the piece also has to finish rendering in time)?
6. **Overclaiming.** List every sentence in LAB_NOTEBOOK.md, RESULTS.md files and any LinkedIn draft that claims more
   than the evidence shows, with the exact fix.
7. **Prior art.** Is "pre-render the first sentence, stream the rest" or "conformal sets for prefetching" already
   well known? Name it if you know it; say so if you're not sure.

Rules: read-only except for scratch files outside the repo; don't modify results; don't run the real-CPU harnesses
(they need a quiet machine). Small simulator runs are fine. Output: a numbered list of findings, each with severity
(fatal / major / minor), evidence (file:line or commit), and the smallest fix. End with: "Would I let this be posted?
yes / only with these changes / no".

## Added Nov 28 evening: the theory folder

8. **The theorem (theory/THEOREM.md, theory/lean/Stream.lean).** Does `playEnd` match the playback the simulator and
   real harness actually use (study2/sim2.py `playback`, study7/rt7.py)? If the formal model differs from the code,
   the proof proves the wrong thing: say exactly where. Are the mutations the right ones, or is there a natural
   variant of the claim that would also pass (meaning the statement is weaker than it sounds)? Is the leap from the
   one-reply theorem to the shared-CPU system stated honestly?
9. **Studies 7 and 8.** Check study 7's real-run analysis (study7/analyze7.py) and study 8's preregistration against
   its script (study8/rt8.py). Study 8 may still be running; review its design, not its numbers.
