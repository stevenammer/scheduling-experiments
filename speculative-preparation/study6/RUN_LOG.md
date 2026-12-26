# Things that ran on the box during study 6 (start 12:42:30)

Times are bounded by real clock reads (`date`), not estimates.
- Between 12:42 and 12:51: malcolm night_shift/runner pytest subset (59 tests, about 20 s, normal priority);
  a Gemini API review call (network, seconds of local CPU); See / Spec / Send backup tests (15 files, 120 tests,
  about a minute at nice 15) plus the mutant source check.
- Background, always: Malcolm server, browser, hourly cron job-hunt runs. Load average was 2.2 to 2.8 at 08:14 today
  before any experiment ran.
- Also during the run (added after it ended): a second round of See / Spec / Send backup tests (121 tests), CodeQL fix
  edits, FloorCoach `npm audit` / `npm audit fix --package-lock-only` / `npm install --package-lock-only` (network plus
  some CPU), EFFORT demo shell-manifest regeneration, and a fresh-context Claude reviewer reading files and git history.
