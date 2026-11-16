# Operation Sunday / ACQL: project audit

Audit dates 2026-11-14 and 15, on `main` at `5fc1373`. Nothing was committed, pushed, published by hand or emailed. No odds requests were spent by the audit and nothing was downloaded. Deadeye's maths, the scoring rules, locked forecasts and the website were not changed.

## The report set

| Report | Holds |
|---|---|
| [ARCHITECTURE_OVERVIEW.md](ARCHITECTURE_OVERVIEW.md) | Size, the flow from data to picks, sources of truth, scheduled jobs, built versus documented |
| [PREDICTION_ENGINE_AUDIT.md](PREDICTION_ENGINE_AUDIT.md) | How Deadeye prices a game, Deadeye against the market, factor by factor, weaknesses |
| [ACQL_OPTIMIZATION_REPORT.md](ACQL_OPTIMIZATION_REPORT.md) | Pool results this season, the heavy-favourite experiment, the other coaches |
| [RESEARCH_LAB_ROADMAP.md](RESEARCH_LAB_ROADMAP.md) | What the lab already does, what is broken, the plan for unattended runs |
| [EXPERIMENT_HISTORY.md](../operation-sunday-agents/EXPERIMENT_HISTORY.md) | Every idea tested so far, in one index |
| [NEW_FEATURE_IDEAS.md](NEW_FEATURE_IDEAS.md) | 30 ideas, ranked |
| [CODE_CLEANUP_REPORT.md](CODE_CLEANUP_REPORT.md) | What the scan found, each change and its proof, what was left alone |
| [PERFORMANCE_REPORT.md](PERFORMANCE_REPORT.md) | Timings, where the time goes, opportunities |
| [TESTING_REPORT.md](TESTING_REPORT.md) | Baseline, regression, new tests, what was not tested |
| [TECHNICAL_DEBT.md](TECHNICAL_DEBT.md) | 23 items with cost, fix and whether it needs you |
| [NEXT_PHASE_ROADMAP.md](NEXT_PHASE_ROADMAP.md) | Decisions, then four phases |
| [scripts/](scripts/) | The pool analysis and heavy-favourite experiment, and the archive result |

## 1. Overall health

The code is in good shape: 241 modules, 83,897 lines, no unimported module, three small duplicated function bodies, no bare `except`, and 843 tests passing on the same 30 steps CI runs. Production and research are separate and a test keeps them so.

The faults found were operational, not in the design. Jobs ran late or were refused for weeks, and the evidence was in the log and on no screen.

## 2. Findings

| ID | Finding | Evidence | Status |
|---|---|---|---|
| A-1 | **The cloud-mail snapshot was refused on every upload from 2026-10-24** while cloud sending was on. The PC left the card email and Sunday brief to GitHub, which held a copy from 2026-10-23 | 314 log lines; the story writer's key is stored as a bare sealed string, which the blanking step missed | **Fixed, tested, and seen working**: uploaded at 03:36 on 2026-11-15. What GitHub sent in between was not checked |
| A-2 | **The midday jobs do not run at midday.** The PC is usually asleep; the 12:30 training job ran between 4:14 and 5:46 pm on most days and at 11:51 pm on Thursday 2026-11-12, after the deadline | Task Scheduler, PFM report times, the log. Wake timers are off on battery | The lateness itself is your PC's setting. **Now shown on Readiness**, and the lock no longer depends on it (A-3) |
| A-3 | Only week 9 has a locked lab forecast. Weeks 8 and 10 were missed | `data/training/lab/locked/` | **Fixed 2026-11-15**: the night run on deadline day writes an early lock, scored only when the midday one is missed. Rehearsed; the first real one is due Thursday 2026-11-19 |
| A-4 | Three full training runs overlapped on 2026-11-12/13 | three run folders finishing within 12 minutes | **Fixed and tested** |
| A-5 | A refused request to the Integrity Center or the Lab reset the connection about one time in ten. This was the one flaky test | 68 of 800 before | **Fixed**: 0 of 800 |
| A-6 | Deadeye's saved cards trail the market line on the true record | 72 games: -0.0099 (-0.0123 to -0.0076), picks 44 v 46. **With week 10 in (80 games): -0.0064 (-0.0138 to +0.0009), picks 47 v 49: no longer clear of zero** | No change. `market-only-1` registered 2026-11-15 to settle it |
| A-7 | The six-pick gap between Deadeye's card and yours comes only from weeks whose card was rebuilt. On record weeks you lead 46 to 44 | pool report, section 2 | Reported |
| A-8 | Heavy favourites are credited 47 to 48% of the time over 2,000+ games, and the pool puts 70% of its picks on them | experiment `acql-lined-games-1` | Confirmed; the pick rule already takes the right side |
| A-9 | `small-favourites-1` cannot reach its 150 games | 8 games in four weeks | **Fixed for new tests 2026-11-15**; this one now reads "about 71 more weeks at this pace" |
| A-10 | `data/site-preview` holds 608 MB of old mock-up pictures | folder sizes | Yours to clear |
| A-11 | Research archives are stale | `nfl26.csv` 10-12, nflverse games 10-23 | A download: needs your yes |
| A-12 | README was out of date; optional packages were listed nowhere | | **Fixed** 2026-11-15 |

## 3. What changed (all uncommitted)

Code, 2026-11-14: `acql/site/snapshot.py`, `acql/integrity/center.py`, `acql/lab/server.py`, `acql/training/__main__.py`, `acql/headless.py`, and the new `acql/runlock.py`.
Code, 2026-11-15 (the roadmap's phase 1): `acql/training/lablocks.py`, `prereg.py`, `bench.py`, `__main__.py`; `acql/headless.py`; `acql/readiness.py`.
Tests: `tests/test_snapshot.py` (+3), `tests/test_training.py` (+4), `tests/test_strategy_lab.py` (+4), `tests/run_tests.py` (+4).
Documents: this folder, `EXPERIMENT_HISTORY.md`, `README.md`, and the new `requirements-optional.txt`.

Reasons and proofs are in [CODE_CLEANUP_REPORT.md](CODE_CLEANUP_REPORT.md). Your working tree also holds another session's uncommitted work (`schedule.ps1`, `run.py`, `.gitignore`, `tests.yml`, `acql/feeds/poolsite.py`, `tests/test_poolsite.py`); only `acql/headless.py` is shared, and the edit there is three lines.

## 4. The brief's eleven points, in one line each

1. **Health:** sound code, weak operations. Five operational faults fixed; the PC's sleep setting is yours.
2. **Architecture:** one process family, one SQLite store, a static site; no rewrite is warranted.
3. **Cleanup:** five justified changes; the scan found no dead modules and almost no duplication.
4. **Performance:** nothing slow. Season load 0.5 s, a week priced in 0.1 s, the site 261 KB gzipped. No speed change made.
5. **Prediction weaknesses:** the 25% model share has no measured value at the deadline and the saved record leans against it; the locked record is not growing.
6. **ACQL:** the lined game is the pool's one structural edge and the pick rule already uses it; no strategy has separated itself on the 72 record games.
7. **Deadeye and market:** cannot be told apart over 6,128 archive games; the market is ahead on this season's saved cards.
8. **Dashboard and website:** read through, not redesigned. The game states, kept-last-good scores and freshness limits asked for already exist and share one token file; no website edit was made because the folder publishes itself.
9. **New features:** 30, led by a second Thursday lock, job health on Readiness, and a named market-only candidate.
10. **Remaining debt:** 23 items, 5 now closed; the top ones left are pool rules written twice, three versions of Deadeye's record, and who sends the email when GitHub's copy is old.
11. **Next phase:** make the record trustworthy and visible before adding anything.
