# Operation Sunday / ACQL: architecture overview

Audit date 2026-11-14, on `main` at `5fc1373` plus the uncommitted work listed in [PROJECT_AUDIT.md](PROJECT_AUDIT.md).
Labels: **Measured** = run today. **Read** = inspected, not run. **Estimate** = judgement, not tested.

## 1. Size and shape (measured)

| Area | Modules | Lines | What it holds |
|---|---:|---:|---|
| `acql/ui/pages` | 29 | 15,490 | One module per desktop page (27 pages) |
| `acql/ui` | 37 | 14,956 | Window, theme, charts, Cinema, RedZone, the website builder (`poolpage.py`) |
| `acql/model` | 38 | 11,895 | Deadeye pricing, forecast log, ledger, backtest, Model Lab |
| `acql/pool` | 37 | 11,066 | Pick sheets, standings, cards, win-the-week planner, side pools |
| `acql/training` | 29 | 10,909 | The research ground: walk-forward studies, strategy lab, locks |
| `acql` top level | 24 | 6,926 | `models`, `repository`, `store`, `headless`, `analytics`, `readiness` |
| `acql/feeds` | 16 | 5,111 | ESPN, Odds API, OddsPapi, PFM, injuries, weather, nflverse |
| `acql/site` | 16 | 4,104 | Publishing, emails, cloud snapshot, the locked page |
| `acql/lab`, `acql/integrity`, `acql/sources` | 15 | 3,440 | Local Lab, Integrity Engine, spreadsheet parsers |
| **Total** | **241** | **83,897** | |
| `tests/` | 27 files | 12,731 | 843 tests after today's additions |

The website is one generated page: 68 ordered pieces of HTML, JS and CSS under `acql/ui/pool_page`, `pool_modes` and `pool_explain`, assembled by `acql/ui/poolpage.py`.
`nfl_pickem/` is a separate confidence-pool project with its own tests. It shares no code with `acql/` and is not part of ACQL scoring.

No module in `acql/` is unimported (static scan). Only three small function bodies are duplicated anywhere in the package.

## 2. The flow, end to end

```
COLLECT                      VALIDATE                  PRICE                        DECIDE                    SHOW / RECORD
-------                      --------                  -----                        ------                    -------------
pick sheets (.xls)  ──┐
stats.xls exports   ──┼─ sources.discover ─ repository.load_season ──────────────► Season (models.py)
ACQL Dashboard.xlsx ──┘   (identified by content;      │  conflicts kept,                │
                           stats.xls wins)             │  never dropped                  │
ESPN scoreboard ──── feeds/results ─ keep_readable ────┘                                 │
Prediction Tracker CSV ─ predictions.refusal ─► store "forecasts" ─┐                     │
The Odds API ──── feeds/odds (budgeted) ─► store "odds" ───────────┼─► model/pricing.price ─► analytics.predict_margin
OddsPapi (backup, off) ─ feeds/crosscheck                          │     market + share × models      (pool line applied)
injuries / weather / PFM ─ evidence only, never a pick ────────────┘            │                        │
                                                                                 │                        ├─► pool/weekplan (win-the-week card)
feeds/oddslock: Thursday 6:30 pm or first kickoff ─► lines, weight and card held    │                        ├─► pool/moneyplan, survivor, bigloser
model/known.keep: scouting snapshot, frozen at the deadline                      │                        │
pool/cards.record_model: Deadeye's card as it stood ◄────────────────────────────┘                        │
                                                                                                           ▼
                                      desktop (ui/app.py, 27 pages)   website (ui/poolpage.py ─► site/webpublish ─► GitHub Pages)
                                      emails (site/cardmail, sundaybrief, autopsybrief; cloud: site/snapshot + cloud-mail.yml)
                                                                                                           │
HISTORY / RESEARCH: model/ledger + forecastlog (SQLite) ─► training/record (saved cards scored) ◄──────────┘
                    data/tracker + data/nflverse ─► training/study, strategylab ─► lablocks (hash-chained weekly locks)
```

One process family runs all of it: the window (`ui/app.py`) and the windowless jobs (`headless.py`) call the same loaders. There is no server and no second copy of the Python rules.

## 3. Sources of truth (read, consistent with `repository.py`)

| Data | Authority | Where enforced |
|---|---|---|
| Standings, W/L, money, Big Loser, Suicide | newest `stats.xls` | `repository.py`, `pool/standings.py`, `pool/rulings.py` |
| Slates, pool lines, every coach's picks | commissioner pick sheets | `pool/picks.py` |
| Final scores | graded sheet, else ESPN | `feeds/results.py`, `feeds/recheck.py` |
| Crediting a lined game | `analytics.line_need`: favourite must win by at least the line; exactly the line goes to the favourite | `analytics.py`, `feeds/results.py` |
| Thursday deadline | `feeds/oddslock.py` (Thursday 6:30 pm local on this PC: the code's default is 6:00 and the stored setting says 6:30; or the first kickoff if sooner) | every pricing path asks `oddslock.locked_for` |
| Deadeye's weekly record | `pool/cards.py` (card as saved), `model/known.py` (frozen snapshot), `model/ledger.py` | `training/record.py` scores only cards saved before the lock |
| Research forecasts | `data/training/lab/locked/*.json` + `chain.jsonl` | `training/lablocks.py` (exclusive create, read-only, hash chain) |
| Everything the app writes | `data/acql.db` (SQLite, one `docs` table plus the forecast-log tables) | `store.py` |

## 4. Production and research are separate (verified)

- The dashboard never imports `acql.training`; a test enforces it. `headless._heal_training` starts training as a separate process.
- The training ground reads the database from a copy (`study.books()`), writes only under `data/training/` (self-ignoring), and has no code path that writes a pick, a card or a production constant.
- Promotion is manual in three places: the Model Lab's rule (150 games, 0.010 log loss, range clear of zero), `PROTOCOL_2`'s gates in `strategylab.py`, and `agent_record promotion-check`, which blocks without an owner approval file.
- `CONSENSUS_WEIGHT` (0.25) in `model/predictions.py` is the one production constant every study measures. It is unchanged by this audit.

## 5. Scheduled jobs (measured from Task Scheduler and the log)

| Task | Trigger (Central) | Command | Wake |
|---|---|---|---|
| ACQL Daily | every day 3:00 am | `acql.headless --daily` | yes |
| ACQL Game-day poll | Thu/Sun/Mon 9 am to midnight, every 10 min | `acql.headless --poll` | no |
| ACQL Deadeye email | Tue/Wed/Thu 12:00 | `acql.headless --email` | yes |
| ACQL Training | Tue/Wed/Thu 12:30 | `acql.training weekly` | yes |
| ACQL Predictions | Tue/Wed/Thu 1:00 pm | `acql.headless --predictions` | yes |
| ACQL Sunday brief | Sun 9:00 am | `acql.headless --brief` | yes |
| ACQL Pool files | every 15 min (online only when due) | `acql.feeds.poolsite --scheduled` | no |
| ACQL Overnight (added 2026-11-15) | Fri 3:00 am | `acql.training overnight --email` | yes |

GitHub Actions: `tests.yml` (every push, Windows and Linux), `build.yml` (release builds), `cloud-mail.yml` (hourly emails from the encrypted snapshot), `heartbeat.yml`.

The midday tasks do not run at midday. See [PROJECT_AUDIT.md](PROJECT_AUDIT.md) finding A-2: this PC is usually asleep then, and the tasks run when it next wakes.

## 6. What is implemented versus documented

| Claim in the docs | State |
|---|---|
| Leak-safe chronological backtests, held-back seasons, Holm correction | Implemented and tested (`walkforward.sealed`, `strategylab.sealed`, `test_training`, `test_strategy_lab`) |
| Weekly locked forecasts as the only true out-of-sample test | Implemented, but only **one** week (week 9) is locked. Weeks 8 and 10 were missed (A-2). From week 11 the night run also writes an early lock (built 2026-11-15) |
| Deadline-eligible forecast log | Implemented (`forecastlog.determine_eligibility`) |
| Cloud emails while the PC is off | Implemented, but the snapshot upload was refused 314 times from 2026-10-24 to today. **Fixed today** (A-1) |
| Three research agents plus a `research-cycle` skill | Implemented as invoked, sequential agents. Not scheduled, by design |
| Hypothesis bench (`training/bench.py`) | Implemented; never used (`data/training/bench.json` does not exist) |
| README "seven pages", "over 200 tests" | Out of date: 27 pages, 843 tests |
| One experiment history | Did not exist; the record was spread over six places. Added today as [EXPERIMENT_HISTORY.md](../operation-sunday-agents/EXPERIMENT_HISTORY.md) |

## 7. What should stay as it is

The merge policy with visible conflicts, SQLite as the one store, the static single-page website, the page-by-page desktop refresh, the lock on each week at the deadline, and the wall between `acql/training` and the app. None of these showed a fault in this audit, and each is covered by tests.
