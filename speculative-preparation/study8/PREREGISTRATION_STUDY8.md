# Preregistration, study 8: a powered replication on the real N100

Written November 28, 2026 (see commit time), after study 7's real run and BEFORE any study-8 episode ran.

## Why

Study 7's real run (12 episodes, N = 10 calls, 3 Piper workers) put first-sentence-only 54% below whole replies on mean
extra wait beyond the bridge, but the interval (-79% to +9%) touched zero, so its gate failed. Per-episode differences
had SD 0.356 s. Two whole-replies episodes blew up (mean extra 1.08 s and 0.79 s); no first-sentence episode went
above 0.25 s. A bootstrap power estimate from study 7's episodes gives about 0.89 at 30 episodes. This is a new,
preregistered replication on fresh seeds; study 7's failed gate stands as reported.

## Design (fixed now)

Real N100, real Piper, study 7's harness (study7/rt7.py run_episode, leak-free predictor, concurrency logging), N = 10,
whole replies with study 7's tuned k (9) vs first-sentence-only with study 7's tuned theta (0.06), both from
study7/results/prediction7.json. Fresh seeds 5900-5929 (30 episodes). Order alternates by seed: even seeds whole then
first, odd seeds first then whole. Nothing else heavy runs on the box; anything that does is logged in RUN_LOG.md.

## Gates

- H1 (primary): mean extra wait beyond the bridge, first-sentence vs whole, paired bootstrap over episodes (2000
  resamples): the 95% interval lies entirely below zero.
- H2 (blowups): count episodes whose mean extra wait exceeds 0.5 s for each policy. Passes if whole has more blowups
  than first and a one-sided exact McNemar test on the paired episodes gives p < 0.05.
- Reported, no gate: P95 and P99 latency, dead air, share of turns waiting over 100 ms, real render seconds,
  renders-at-once, and order (first vs second position) effects.

## Stop rules

One run. No added seeds. No exclusions. If an episode crashes, it's reported and not rerun.
