# Technical debt register

Audit date 2026-11-14. Each item says what it costs today, what fixing it takes, and whether it needs your say.
Effort: **S** under a day, **M** one to three days, **L** a week or more.

## 1. Operational debt (costs something every week)

| ID | Item | Cost today | Fix | Effort | Needs you? |
|---|---|---|---|---|---|
| D-1 | ~~The Thursday lock depends on the PC being awake at midday~~ | One locked week of three before the fix | **Done 2026-11-15**: the night run on deadline day writes an early lock in the same chain; it is scored only when the midday lock is missed. First real one is due Thursday 2026-11-19 at about 3 am: check Readiness that morning | - | - |
| D-2 | ~~No screen shows a late job, a refused upload or a missed lock~~ | The snapshot upload failed 314 times over three weeks and nothing showed it | **Done 2026-11-15**: Readiness rows "Copy for GitHub" (broken when GitHub is sending from a copy over 30 hours old), "Research lock", and "ran N h late" on the two deadline jobs. Still missing: the Pool files and Predictions jobs are not in Readiness's list | - | - |
| D-3 | Wake timers are off on battery and the PC uses Modern Standby, so "wake to run" is unreliable | Card emails and the training job run hours late | Windows power setting, or keep it plugged in on Thursdays | none | Yes: your PC |
| D-4 | The research archives are refreshed only by hand | `nfl26.csv` is from 2026-10-12, nflverse `games.csv.gz` from 2026-10-23. The weekly run's "this season" numbers come from the dashboard's own books, so they are current; the archive side is five weeks behind | `python -m acql.training fetch --refresh`, or `{"refresh_archive": true}` in `data/training/settings.json` | none | Yes: each is a download |
| D-5 | ~~When cloud sending is on and the snapshot GitHub holds is old, the PC still steps aside~~ **Done 2026-11-15** on your yes: past 24 hours the PC sends the card email and Sunday brief itself (GitHub may send too, from its old copy) | For three weeks the emails came from a three-week-old copy, or not at all (not checked) | `pc_should_skip` returns False when the last upload is older than a day, and says so in the log | S | Yes: it changes who sends |
| D-6 | `data/site-preview` is 608 MB of old mock-up pictures | Disk only (git-ignored, not in the snapshot) | Delete the folder | none | Yes: your files |

## 2. Correctness risks (no fault seen, but one waiting)

| ID | Item | Risk | Fix | Effort |
|---|---|---|---|---|
| D-7 | **Pool rules exist twice**: Python (`analytics.line_need`, `pool/bigloser.py`) and the website's JavaScript (`050-…js`, `060-…js`, `blownChance`) | A fix in one does not reach the other; this has happened once (Big Loser recalibration) | Ship the numbers in the page's data; JavaScript applies live scores only. Open since 2026-10-24 | M, and the site is public: mock-up first |
| D-8 | Three versions of Deadeye's record: the saved card, the ledger, and a replay | The replay differs from the saved card on 4 of 99 games; pages do not all show the same one | Make the saved-before-lock record the headline; label replays | S-M |
| D-9 | The snapshot's last check refuses a database containing the letters `plain:` anywhere | A story or note with those letters would block every upload again. A test now documents this | Check for the sealed shape (`plain:` followed by base64) instead of the bare letters. Left alone today because it narrows a safety check | S, your say |
| D-10 | `snapshot._db_copy` ends with `store.use(None)` rather than restoring the path it found | Harmless in the app; a test that forgets it would write to the real database | Restore the previous path | S |
| D-11 | ~~A pre-registered test can be registered with no chance of reaching its sample~~ | `small-favourites-1`: 8 of 150 games in four weeks | **Done 2026-11-15**: gate in `bench.approve`, pace in every test's reading | - |
| D-12 | CSV exports in `model/forecastlog.py` write in place | A crash mid-write leaves a cut-off export (they can be regenerated). Open since 2026-10-24 | `config.write_atomic` | S |

## 3. Code debt

| ID | Item | Measured | Fix | Effort |
|---|---|---|---|---|
| D-13 | Broad exception handlers | 426 `except Exception`, 62 of them `pass` only (363 total in October). No bare `except` | Not a sweep. When a module is next touched, route its silent ones through `logbook.trouble` | ongoing |
| D-14 | Duplicated function bodies | 3 left: `known.kept` = `ledger.kept` (8 lines), `_step_button` in `pages/player.py` and `pages/weekly.py` (7), `_note` in `pages/leverage.py` and `pages/screener.py` (5) | Move the two page helpers to `pages/base.py`; leave the model pair until that code is next opened | S |
| D-15 | The same row-parsing loop twice in `model/predictions.py` (`_load` and `stored_weeks`) | about 10 lines each | One private helper. Protected model code: prove identical output with a fingerprint first | S, your say |
| D-16 | Same-named private helpers with different bodies | `_plain` in 12 modules, `_key` in 11, `_number` in 8 | Leave. They are local variants, not copies; merging them would couple unrelated modules | none |
| D-17 | Very long functions and modules | `theme.stylesheet` 692 lines; `workbook.parse_workbook` 252; `thisweek.build` 232; `ui/app.py` 1,652 lines | Leave unless a change is needed there. They work and are tested | none |
| D-18 | Optional packages were imported but listed nowhere | `anthropic` (story writer, bench, advocate, lab assistant), `Pillow` (brand, visual diff), `lightgbm` and `xgboost` (strategy lab). All are imported lazily and guarded | **Done 2026-11-15**: `requirements-optional.txt`, which `run.py` does not read | - |
| D-19 | 52 `print()` calls outside the command modules | mostly job output that also goes to the log | Leave | none |

## 4. Documentation debt

| ID | Item | Fix |
|---|---|---|
| D-20 | `README.md` described seven pages and "over 200" tests; the app has 27 pages and 843 tests | **Done 2026-11-15**: the Tests section points at `.github/workflows/tests.yml` as the one list, and the page table says it is the original seven |
| D-21 | `schedule.ps1` says the jobs run at fixed times; in practice they run when the PC wakes | One line in its header |
| D-22 | ~~The bench's "known findings" are four sentences in `bench._facts()`~~ | **Done 2026-11-15**: the bench gets every row of the experiment history and the settled list, and refuses an id already there |
| D-23 | `feature-value` study: module and tests exist, no kept output on this PC | Rerun `python -m acql.training features` before citing it |

## 5. Closed since the October audits

| Item | Closed by |
|---|---|
| Tests wrote into the real log | `7ccb86b` (2026-10-24) |
| Website build failed on a shadowed name | `a2f1d76` (2026-10-23) |
| Feed readers trusted the shape of outside data | sprint 2026-10-25 |
| Readiness blocked the window on subprocess calls | sprint 2026-10-25 |
| Cloud snapshot refused on every upload | today |
| Overlapping training runs | today |
| Refused local requests reset the connection (the flaky Integrity test) | today |
| The run lock existed only inside `headless.py` | today (`acql/runlock.py`) |
| The experiment record was in six places with no index | today (`EXPERIMENT_HISTORY.md`) |

## 6. What is not debt

One SQLite store, a static one-page site, no web framework, no service layer, matplotlib imported at startup (measured in October: deferring it saves nothing because the landing page draws charts at once), and the wall between `acql/training` and the app. Each was looked at and should stay.
