# Study 6 result: H1 and H2 NOT confirmed

| N | Policy | P95 (s) | Mean (s) | Dead air mean (s) |
|---|---|---|---|---|
| 10 | whole replies | 1.648 | 0.866 | 0.265 |
| 10 | first sentence | 1.533 | 0.808 | 0.194 |
| 12 | reactive | 3.278 | 1.521 | 1.004 |
| 12 | whole replies | 3.448 | 1.527 | 1.032 |
| 12 | first sentence | 5.452 | 1.382 | 0.817 |

- H1 (first below whole on P95): N=10 -7.0%, CI -35.0 to +33.3; N=12 +58.1%, CI -51.3 to +82.6. Not confirmed.
- H2 (whole above reactive at N=12): +5.2%, CI -36.6 to +162.5. Not confirmed.
- The N=12 tails come mostly from seed 5701 (whole replies P95 13.0 s, first sentence 8.55 s, 85 turns over 3 s):
  at 12 calls the box is at the edge of capacity and the queue collapses on some episodes. Some of my own work ran
  during the run (RUN_LOG.md: a reviewer agent reading files 12:43-12:53, See / Spec / Send backup tests, FloorCoach npm
  audit/install around 13:50-14:05). No exclusion rule was preregistered, so nothing is excluded.
- Not a gate, consistent with every earlier study: first sentence had the lower mean wait and less dead air at both N.
  Study 7's primary metric (mean extra wait beyond the bridge) was preregistered at its commit, before this analysis ran.
