# Can a small search evolve a good scheduling rule? Two runs, two different answers

Task: `TASK.md`. A Codex model wrote the search; a separate evaluator with instances made after the rules were frozen scored it. Lower regret is better.

| | run 1 | run 2 (same task, rewritten from scratch) |
|---|---|---|
| Random search | 0.23 | 50.3 |
| Greedy | 258 | 59.2 |
| Archive (the idea under test) | 0.19 | 59.9 |
| Earliest due date (one line) | 0.72 | 0.48 |
| Hand-written local search | 0.00 (48/48 optimal) | 0.00 (48/48 optimal) |

Run 1 showed the archive about 19% ahead of random search. Run 2 showed it about 19% behind, and every searched arm lost badly to sorting by due date.
So the result depends on who implemented the search more than on the search idea. No claim survives. The textbook method solved every instance.

The two runs used different hidden instances, and there are only two of them.
