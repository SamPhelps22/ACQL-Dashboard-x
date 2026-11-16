# Code cleanup report

Audit dates 2026-11-14 and 15. Every change below has a stated reason and a proof. Nothing is committed.

## 1. What the scan found (measured, `static_scan` over `acql/`)

| Check | Result | Reading |
|---|---|---|
| Modules nothing imports and no command names | **0** of 241 | No dead modules |
| Identical function bodies in more than one place | 3 groups before today (8, 7 and 5 lines) | Almost none |
| Bare `except:` | 0 | |
| `except Exception` | 426, of which 62 only `pass` | Most carry a `# noqa: BLE001` and a reason; see debt D-13 |
| `TODO` / `FIXME` | 0 | |
| Repeated API requests | none found: odds are budgeted (`feeds/odds.py`, 3 a fetch, 40 held back), ESPN looks are rate-limited by `results.due`, PFM pulls once per update | |
| Unneeded dependencies in `requirements.txt` | none: all seven are imported | Four optional ones were unlisted |
| Slow dataframe work in the app | none in the app's hot paths (pandas is used by the parsers and the training ground) | |
| Repeated file reads | `predictions._LOADED`, `store._CACHE` and `pricing._WEIGHT_CACHE` already cache by the store's stamp | |

The codebase did not need a cleanup pass. The October audits and the 2026-10-25 sprint had already removed the larger problems, and the layout (`model/`, `pool/`, `feeds/`, `site/`, `training/`) is consistent. So the changes here are few and each fixes something measured.

## 2. Changes made

| # | File | Change | Reason | Proof |
|---|---|---|---|---|
| 1 | `acql/site/snapshot.py` | New `_without_sealed`; `_db_copy` now blanks a sealed value in any shape, in any kind of document. The whole-file check after it is unchanged | The upload to GitHub was refused 314 times from 2026-10-24: the story writer's key is a bare sealed string, and only dict fields named `sealed_*` were blanked | 3 new tests. On the real database into a scratch file: 394 documents in, 394 out, only the 6 secret documents changed, real file byte-identical afterwards. Then seen working in the scheduled run (section 4) |
| 2 | `acql/integrity/center.py` | `do_POST` reads the body before it refuses; a bad `Content-Length` is a 400 | A reply sent with the request unread makes Windows reset the connection: 47 of 400 small and 21 of 400 larger refused requests failed in the client. This was the one flaky test in the baseline | 800 of 800 refused requests answer 403 after the change; `test_integrity` 38 pass |
| 3 | `acql/lab/server.py` | The same change | The same pattern | `test_lab` 21 pass |
| 4 | `acql/runlock.py` (new) | `RunLock`: an OS lock on a file | Needed by change 5; the same 20 lines already lived inside `headless.py` | used by both below |
| 5 | `acql/training/__main__.py` | `run_once`: the weekly job's full run holds `data/training/weekly-run.lock` | Three full runs (about 23 minutes each) ran at once on 2026-11-12/13 | 2 new tests |
| 6 | `acql/headless.py` | Imports `RunLock` instead of defining its own copy; the now-unused `import os` removed | Without this, change 4 would have added a duplicate | Lock taken, refused while held, taken again after release; `run_tests.py` and the seven files that touch the jobs pass |
| 7 | `tests/test_snapshot.py`, `tests/test_training.py` | 5 new tests | Cover changes 1 and 5 | 843 tests pass |
| 8 | `requirements-optional.txt` (new) | Lists the four optional packages and where each is used. `run.py` does not read it | They were imported but written down nowhere | No behaviour change |
| 9 | `README.md` | The Tests section points at the CI workflow as the full list; the page table says it is the original seven | Out of date (7 pages, "over 200" tests) | Text only |

### Added 2026-11-15: the roadmap's phase 1

| # | File | Change | Reason | Proof |
|---|---|---|---|---|
| 10 | `acql/training/lablocks.py` | An early lock (`<week>.early.json`) in the same chain; `week_files` picks the file scored (main, else early); writers take turns on the chain; `verify` flags an early lock dated after the main one | Two of three weeks went unlocked because the only lock ran at midday | 4 new tests; a main lock's file is byte-for-byte what it was (no new field); `lab verify` passes on the real chain |
| 11 | `acql/headless.py` | `_early_research_lock`: the daily job starts `lab lock --early` as its own process once the deadline is within 20 hours and the week has no lock | The night run is the one job that reliably runs | 1 new test (started once, not again within 2 hours, not once a lock exists, not when too early, not in a dry run) |
| 12 | `acql/readiness.py` | Rows "Copy for GitHub" and "Research lock"; "ran N h late" on the card email and training jobs | Every fault in this audit was in the log for weeks and on no screen | 3 new tests; shown on the real data |
| 13 | `acql/training/prereg.py`, `bench.py`, `__main__.py` | `weeks_to_go` in every test's reading; `bench.approve` refuses a test needing more than a season unless `--anyway` | `small-favourites-1` has 8 of 150 games after four weeks | 2 new tests |

### Added 2026-11-15: phase 2 (measurements, no pick changes)

| # | File | What it is | Proof |
|---|---|---|---|
| 14 | `acql/pool/cardrecord.py` (new) | Each finished week scored three ways (your card, Deadeye's, the long shot) with your real Big Loser points against the other coaches' real totals. Uses `analytics.week_payouts`; no second copy of the payout rule | Your column equals the pool's own payout in all 9 weeks of the real season; 4 tests |
| 15 | `acql/pool/linedgames.py` (new) | This week's lined games (pool line, market, gap, cover chance, Deadeye's side, the pool's share), with the commissioner's usual line standing in before his sheet; and the season's count on real lines | The count equals the audit script's by hand (41 games, 15, 25); 3 tests |
| 16 | `acql/model/disagree.py` (new) | The games where Deadeye and the line alone take different sides. Reads pricing; changes nothing | The same six games the audit found; 1 test |
| 17 | `acql/ui/pages/reportcard.py`, `leverage.py` | Two cards on Report card, one on Leverage | Photographed in the real window, hidden, on a scratch database at 1500 and 1366 wide; the open-every-page run passes |
| 18 | `tests/test_phase2.py` (new), `.github/workflows/tests.yml` | 8 tests and their CI step | pass |

| 19 | `acql/training/overnight.py` (new), `__main__.py`, `schedule.ps1` | The overnight run and its Friday 3 am task | 2 tests; one real run; task registered |
| 20 | `acql/training/prereg.py` | `market-only-1` registered on your yes | 1 test; the earlier plans' fingerprints unchanged |
| 21 | `acql/model/comparison.py` (new), `acql/ui/pages/modellab.py` | "Is Deadeye working?" cards: every source, read the same way round | 2 tests; values match the reports; photographed at 1500 and 1366 wide |

| 22 | `acql/site/snapshot.py` | `pc_should_skip`: when GitHub's copy is over 24 hours old (or was never uploaded), the PC sends the card email and Sunday brief itself, and logs why | 1 new test; today's real state still leaves them to GitHub (copy 0.8 h old) |

None of these touches a pick, a card, the scoring or the website. Change 10 changes which pre-deadline file the research test reads when a week has two; `PROTOCOL_2` and its gates are as they were.

Files touched that another session had uncommitted work in: `acql/headless.py` (last written 2026-11-05). The edit there is three anchored lines and leaves that session's changes as they were.

## 3. Looked at and left alone, with reasons

| Candidate | Why not |
|---|---|
| The duplicated parsing loop in `model/predictions.py` (`_load` / `stored_weeks`) and `known.kept` = `ledger.kept` | Protected model code. A refactor there needs your say and an output fingerprint; the gain is 20 lines |
| `_step_button` and `_note`, each in two page modules | 7 and 5 lines; moving them touches four pages for no measured benefit. Listed as debt D-14 |
| The 426 broad handlers | A sweep would change error behaviour in 100+ modules at once. They are the app's "never fail a page over this" rule, most with a stated reason |
| The 692-line `theme.stylesheet`, the 1,652-line `ui/app.py` | They work, they are tested by the open-every-page run, and nothing measured is slow because of them |
| Speeding up `pricing.price` | 0.095 s for a week, 0.003 s cached. Nothing to gain |
| The website's JavaScript copy of the pool rules | The right fix (numbers from Python) changes the public site: mock-up first, your yes |
| The snapshot's `plain:` check | Narrowing a safety check is your decision (debt D-9) |
| Type hints | The package already uses them throughout (`from __future__ import annotations` in every module read) |

## 4. Seen working in production

The 3:00 am daily job on 2026-11-15 was the first scheduled run after change 1. Its result is recorded in [TESTING_REPORT.md](TESTING_REPORT.md), section 5.
