# Testing report

Audit dates 2026-11-14 and 15. Every figure here was run on this PC unless it says otherwise. No test was removed or weakened.

## 1. Baseline, before any change

The 30 steps `.github/workflows/tests.yml` runs, one at a time, on the untouched working tree.

| Result | |
|---|---|
| Steps | 30 |
| Tests | 838 |
| Passed | 29 steps |
| Failed | 1: `tests/test_integrity.py`, one error, `ConnectionAbortedError` on a local request |
| Time | 322 s |

The failure did not repeat on a second run. It was reproduced on purpose: 68 of 800 refused requests to a scratch Integrity Center reset the connection. It was a real fault in the server, not in the test (see [CODE_CLEANUP_REPORT.md](CODE_CLEANUP_REPORT.md), change 2).

## 2. After the changes

| Result | |
|---|---|
| Steps | 30 |
| Tests | **843** |
| Failed | **0** |
| Time | 257 s |

| Step | Tests | Step | Tests |
|---|---:|---|---:|
| `packaging/guard.py` | pass | `test_mail_retry` | 8 |
| `run_tests.py` | 354 | `test_model_lab` | 38 |
| `test_agent_record` | 10 | `test_pfm` | 39 |
| `test_calibration` | 25 | `test_poolsite` | 15 |
| `test_chaos` | 8 | `test_pushalerts` | 8 |
| `test_explain` | 13 | `test_record` | 7 |
| `test_four_features` | 29 | `test_research_lab` | 14 |
| `test_gameday_live` | 33 | `test_site_layout` | 11 |
| `test_guard` | 8 | `test_site_quality` | 13 |
| `test_integrity` | 38 | `test_snapshot` | 9 (was 6) |
| `test_lab` | 21 | `test_strategy_lab` | 26 |
| `test_league_modes` | 18 | `test_sunday` | 6 |
| `test_leverage` | 8 | `test_training` | 53 (was 51) |
| `test_live_modes` | 15 | `test_upgrades` | 16 |
| `python -m acql.checks` | 8 checks pass | `python -m acql.ui.app --smoke-test` | every page drawn once |

After the last code edit (`acql/headless.py` using the shared lock), these were run again and passed: `run_tests.py` (354), `test_mail_retry`, `test_sunday`, `test_pushalerts`, `test_snapshot`, `test_poolsite`, `test_upgrades`, `test_training`, and the guard. The other 20 steps were not run a third time; the edit does not reach them.

On the morning of 2026-11-15 only documents, `README.md` and `requirements-optional.txt` changed. The guard was run again and passed.

### After the roadmap's phase 1 (2026-11-15, later)

| Result | |
|---|---|
| Steps | 30 |
| Tests | **853** |
| Failed | **0** |
| Time | 560 s (a game day: the poll and the pool site were running beside it) |

Changed from 843: `run_tests.py` 354 to 358, `test_strategy_lab` 26 to 30, `test_training` 53 to 55.

One failure on the way, caught and fixed before this run: `test_nothing_in_the_dashboard_imports_the_training_ground` reads every app file for the training package's name, and a hint on the new Readiness row spelled out the command. The hint now puts the name together the way `headless.py` does.

After that run, one more edit was made (`headless.run` wraps the new early-lock step so it can never fail a scheduled run). `run_tests.py` (358), `test_mail_retry`, `test_sunday`, `test_snapshot` and the guard were run again and passed; the other steps were not.

### After phase 2 (2026-11-15, evening)

| Result | |
|---|---|
| Steps | 31 (one new: `tests/test_phase2.py`, 8 tests) |
| Tests | **861** |
| Failed | **0** |
| Time | 205 s |

The Report card and Leverage pages were also photographed in the real window (hidden, scratch database) at 1500 and 1366 wide and looked at: the three new cards draw without clipping.

### After phase 3 (2026-11-15, night)

31 steps, **866 tests, 0 failed**, 330 s.

## 3. New tests

| Test | Proves |
|---|---|
| `test_snapshot.DatabaseCopy.test_a_sealed_value_in_any_shape_is_blanked` | A sealed secret is emptied whether it is a `sealed_*` field, a bare string, the odds key, or nested in another kind of document, and nothing else is touched |
| `…test_the_real_database_is_left_alone` | The copy never writes to the source |
| `…test_words_that_only_look_like_a_mark_still_stop_the_upload` | The last check still fails closed |
| `test_training.OneRunAtATime.test_a_second_run_is_not_started_while_one_is_going` | A second full run is refused while one holds the lock, and allowed afterwards |
| `…test_the_lock_is_let_go_when_a_run_fails` | A run that raises releases the lock |
| `test_strategy_lab.Locks.test_an_early_lock_counts_only_when_the_main_one_is_missing` | The early lock is scored alone; once a main lock exists it is the one scored; a main lock's file has no new field |
| `…test_no_early_lock_after_the_main_one_or_the_deadline` | Both are refused and nothing is written |
| `…test_an_early_lock_dated_after_the_main_one_is_caught` | `verify` reports it |
| `…test_the_scored_forecast_is_the_one_that_counts` | `locked_rows` reads the early file's chances, then the main file's, under one week label |
| `run_tests.TestTrainingCatchUp.test_the_night_run_starts_the_early_research_lock_once` | Started 15 hours before the deadline, not again within 2 hours, not once a lock exists, not when too early, not in a dry run |
| `run_tests.TestJobHealth` (3 tests) | A copy for GitHub 21 days old is "broken" when GitHub sends and a note when it does not; a missed and a due research lock; a deadline job that started at 11:51 pm reads "Ran 12 h late" |
| `test_training.PreRegisteredTests.test_a_test_that_cannot_finish_says_so` | 8 games in 4 weeks reads "about 71 more weeks at this pace, longer than a season" |
| `…test_the_bench_refuses_a_test_that_cannot_reach_its_games` | Refused as needing 75 weeks; `--anyway` registers it; a common group registers |

## 4. Checks made outside the test suite

| Check | Method | Result |
|---|---|---|
| Snapshot copy on the real database | `_db_copy` into a scratch file; compared document by document | 394 in, 394 out; 6 changed, all secrets; real database byte-identical |
| Refused requests | 800 POSTs without the header to a scratch server | before: 68 reset; after: 0 |
| Lock chain | `python -m acql.training lab verify` | every lock as written |
| Leak safety | the scramble tests inside `test_training` and `test_strategy_lab` | pass |
| Scoring rule on real games | 137 decided games graded with `Game.winner`; 41 lined games listed with line, margin and credited side | consistent with `line_need`, including two wins by exactly a whole-number line credited to the favourite |
| Curve on heavy favourites | 2,414 archive games | says 47.8%, happened 46.9% |
| Real log untouched by the audit's scripts | byte count before and after each | 0 bytes |
| Thursday's early lock, rehearsed | the real week-11 forecasts priced and locked into a scratch folder | 13 games in 78 s; chain verifies; the real locks folder unchanged |
| The new job step on the real data | `headless._early_research_lock` with nothing allowed to start | returns False (102 hours before the deadline); no error |
| The new Readiness rows on the real data | `readiness.build` on a scratch copy | "Copy for GitHub: Uploaded 13 min ago (10 MB)", "Week 10's research forecasts were never locked", card email "Ran 12 h late", training "Ran 11 h late" |

## 5. Seen working in a scheduled run

The 3:00 am daily job on 2026-11-15 was the first after the snapshot fix:

```
[2026-11-15 03:36:01] headless: done in 96s
[2026-11-15 03:36:24] headless: snapshot uploaded for GitHub (10379 KB)
```

That is the first successful upload since 2026-10-23 02:48. The job itself finished with result 0.

## 6. Not tested

- **The first real early lock.** It is due at the 3 am run on Thursday 2026-11-19. Until then it has only been rehearsed.
- What GitHub's cloud job sent between 2026-10-24 and 11-14, and whether today's Sunday brief arrives from the new snapshot. Check your inbox.
- The live website in a browser, on a phone or in dark mode.
- The desktop pages by eye. The open-every-page run draws each one but nobody looked.
- The Excel write-back against a workbook open in Excel.
- A real email, a real publish, a real odds fetch: none was triggered by hand.
- The frozen (PyInstaller) build.
- `pip-audit`: still not installed (a download).

## 7. Gaps in coverage

| Gap | Why it matters | Suggested test |
|---|---|---|
| Nothing compares the website's JavaScript rules with Python's | the long-standing duplication | feed both the same finished week and compare credited sides and Big Loser points |
| ~~No check that a week is locked each Thursday~~ | two of three weeks were missed with every test green | **added 2026-11-15**: the "Research lock" row on Readiness |
| ~~No check of job timing~~ | jobs ran hours late unnoticed | **added 2026-11-15** for the two deadline jobs ("Ran N h late") |
| No scripted phone-width test | done by hand in October | the iframe method in the dev notes, as a test |
| `pc_should_skip` when the snapshot is old | the PC stepped aside for three weeks | covered when debt D-5 is decided |
