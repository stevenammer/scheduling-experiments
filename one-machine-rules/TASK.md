Write one file, search.py, in this directory. Python 3.10 standard library only. No network, no subprocesses, no file access, no threads. Do not read anything outside this directory.

Problem: one machine, all jobs ready at time 0, no preemption. A job is [id, p, w, d] (integers: processing time, weight, due date). A schedule is a permutation of ids. Cost = sum of w * max(0, completion - d). Instances have 8, 10 or 12 jobs, with tight, loose, mixed or heavily tied due dates.

Required:
- schedule(rule, jobs) -> list of ids. A priority rule defined by `rule`, optionally followed by bounded adjacent-swap / insertion improvement. Deterministic. Under 50 ms per instance. Must not solve exactly (no DP, no enumeration, no branch and bound, no unbounded local search).
- search(arm, seed, tuning, evaluate) -> rule. `tuning` is a list of job lists. `evaluate(rule)` returns mean regret on `tuning` (lower is better) and may be called at most 128 times; call 129 raises. `rule` is a JSON-serialisable dict.
  arm "uniform": sample rules uniformly at random, keep the best.
  arm "greedy": mutate the single best rule so far.
  arm "archive": keep a small fixed-size archive of good, different rules and mutate or cross them.
All three arms use the same bounded integer rule space and the same features. Deterministic for a given seed. Each search must finish within 60 seconds. Give every arm an equally honest implementation.
