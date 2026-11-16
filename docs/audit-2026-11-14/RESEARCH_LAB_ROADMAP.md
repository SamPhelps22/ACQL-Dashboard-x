# Research lab roadmap

Audit date 2026-11-14. Aim: Operation Sunday proposes, tests and reports on its own, and a person approves anything that changes a pick.

## 1. What already exists (verified)

The brief lists ten things an autonomous lab must do. Eight exist in code today.

| # | Capability | State | Where |
|---|---|---|---|
| 1 | Generate hypotheses | Partly. Rules over the run notebook write `hypotheses.json`; the bench can ask Claude for one constrained test | `training/journal.py`, `training/bench.py` |
| 2 | Find weaknesses in the current model | Yes, weekly | `training/study.py` scorecards, `calibration.py`, `model/autopsy.py` |
| 3 | Propose features | Manual. Each feature study was written by hand | `training/featurevalue.py`, `features.py` |
| 4 | Develop strategies | Yes: 24 first-round candidates plus an automatic second round built only from development results | `training/strategylab.py` |
| 5 | Run experiments | Yes | `python -m acql.training run / lab run` |
| 6 | Backtest chronologically | Yes, with a scramble test that proves no result leaks backwards | `walkforward.sealed`, `strategylab.sealed` |
| 7 | Compare with baselines | Yes: Deadeye and the market on identical games, both objectives apart | `strategylab.PROTOCOL_2`, `training/record.py` |
| 8 | Judge significance | Yes: week-clustered ranges, Holm over every candidate ever tried, minimum games and weeks | `strategylab.holm`, `scorecards.py` |
| 9 | Document findings | Yes per run; now also one index | reports under `data/training`, [EXPERIMENT_HISTORY.md](../operation-sunday-agents/EXPERIMENT_HISTORY.md) |
| 10 | Recommend for promotion | Yes, and only recommend: `nominee.json`, `champions.json`, `agent_record promotion-check` | never writes production |

Experiment records already carry what the brief asks for: ID, hypothesis, features, data period and fingerprint, deadline timing, baselines, metrics, uncertainty, leak and overfitting checks, and a recommendation (`docs/operation-sunday-agents/experiment-record.schema.json`, `registry.jsonl`).

So the work is not to build a lab. It is to make the one that exists **run reliably, unattended, and remember**.

## 2. What is broken or missing (measured)

| # | Gap | Evidence |
|---|---|---|
| G-1 | **The locked record is not growing.** It is the only real out-of-sample test | 1 locked week of 3. The lock needed the PC awake in the 12 hours before the 6:30 pm deadline; the task ran at 4:17 pm in week 9, at 11:51 pm in week 10, and not at all in week 8. **Fixed 2026-11-15** (step 1, option A) |
| G-2 | Runs overlapped | Three full 23-minute runs at once on 2026-11-12/13. **Fixed today** (`training/__main__.run_once`) |
| G-3 | The history was in six places | The bench's list of "known findings" is four hard-coded sentences. **Index written today** |
| G-4 | The hypothesis queue only says "wait" or "stop" | `hypotheses.json` today: 8 "wait", 8 "stop", nothing new |
| G-5 | The bench has never been used | no `bench.json`; it needs the story writer's key and a person to type `approve` |
| G-6 | No overnight run or morning report | the weekly run is the only schedule; its result reaches the Model Lab, not an inbox |
| G-7 | A test can be registered that cannot finish | `small-favourites-1`: 8 games of 150 after four weeks. **Fixed 2026-11-15**: pace shown on every test, gate on the bench |
| G-8 | The archives are stale | `nfl26.csv` is from 2026-10-12, nflverse `games.csv.gz` from 2026-10-23. Refreshing is a download and needs a yes |

## 3. The plan

### Step 1: make the Thursday record certain (option A built 2026-11-15)

**Built:** `lablocks.lock(..., early=True)` writes `<season>-w<week>.early.json` into the same hash chain. The daily job starts it as its own process once the deadline is within 20 hours (`headless._early_research_lock`), so the 3 am run on deadline day writes it. `week_files` picks the file that is scored: the main lock when there is one, otherwise the early one. The rule is in force from 2026 week 11 and was written before any such week was played. Two locks being written at once take turns on the chain. Six tests cover it, and Thursday's lock was rehearsed into a scratch folder on 2026-11-15: 13 games priced in 78 seconds, chain verified, real folder untouched. Readiness now has a "Research lock" row. `PROTOCOL_2` and its gates are unchanged.

The options as they were put, three ways in order of preference. Each keeps every lock written before the deadline and never rewritten.

| Option | Change | Cost |
|---|---|---|
| A. Two locks, the later one counts | The 3 am Thursday daily job writes `<week>.early.json` into the same chain; the 12:30 job writes the main lock when the PC is awake. Scoring uses the main lock when it exists, else the early one. The rule is fixed before any game | About 60 lines in `lablocks.py` plus tests. A protocol change, so it starts from a named week and is written into `PROTOCOL_2`'s notes |
| B. Widen the window | `LOCK_WINDOW_S` from 12 to 16 hours, and the 3 am daily job calls the lock | Five lines. The lock then always uses Wednesday night's line, never Thursday's |
| C. Keep the PC awake on Thursdays | Windows power settings: wake timers on battery, or stay plugged in | No code. Depends on the laptop |

Recommended: A. It costs no freshness when the PC is awake and loses no week when it is not.

### Step 2: one notebook the lab reads

- Turn [EXPERIMENT_HISTORY.md](../operation-sunday-agents/EXPERIMENT_HISTORY.md) into `experiment-history.json` beside it, one entry per row with the schema's field names.
- `bench._facts()` reads it instead of its four hard-coded lines, so a proposal is checked against everything tried.
- `python -m acql.training history` prints it and appends closed experiments from `registry.jsonl` and `prereg` automatically.

### Step 3: the overnight run (built 2026-11-15, not yet scheduled)

**Built:** `acql/training/overnight.py`, `python -m acql.training overnight [--email] [--again]`. Stages: training run (if 6+ days old, under its own lock), saved record, pre-registered tests, locks (verify and judge, read only). Each stage is written to `data/training/overnight/<date>/status.json` as it finishes; a rerun the same day does only what failed or never ran. Below-normal priority, its own lock, never online. The page is `data/training/overnight/latest.md`. Not done: the archive-refresh stage (a download), a wall-clock budget per stage, and scheduling it.

The plan as written:

A new command, `python -m acql.training overnight`, started by the 3 am daily job on one night a week. It reuses what exists.

| Requirement in the brief | How |
|---|---|
| Respect resource limits | one process (the run lock added today), a wall-clock budget from `workflow-config.json` (30 minutes an experiment), below-normal priority |
| Never touch production | already true: reads a copy of the database, writes under `data/training` |
| Save progress, recover from interruption | each stage writes its result file when done; a rerun skips stages whose file matches the data fingerprint |
| Record failures | every stage's error goes into the run's `issues.json` and the notebook |
| No duplicate experiments | a spec's hash is looked up in the registry before it runs |
| A readable summary by morning | `overnight.md`: what ran, what changed since last week, the saved record, the locked record, anything that crossed a gate, what it proposes next. Emailed to you only, by the existing mailer |

Stages: refresh nothing (downloads stay manual) → weekly run if due → score the saved record → score the locks → score pre-registered tests → write the summary.

### Step 4: better hypotheses

- ~~A sample-size gate on registration~~ **built 2026-11-15** (`bench.pace`, `prereg.weeks_to_go`).
- Widen the bench's vocabulary a little, still closed-form: a share for the models (0 to 0.25), a shift on lined games only, a shift by line movement. Each is one number, so nothing can look at results.
- Feed the queue from disagreement: games where Deadeye and the market took different sides are the only games where a change can matter (6 of 137 this season). List them weekly with outcomes.

### Step 5: two objectives, two scoreboards

Already separate in `PROTOCOL_2`. Add the missing ACQL measurements as standing reports, not as model candidates: the app's rule on real pool lines (`acql-lined-games-2`) and what each card has actually won (`acql-week-winner-1`).

## 4. Promotion rules (unchanged, restated)

A candidate reaches you only with all of these: a spec frozen before its test games; identical games, deadline and scoring for candidate, Deadeye and market; chronological evaluation; the leak check; Holm over everything tried; the minimum games and weeks; an independent validation record; and the experiment's row in the history. Even then `promotion-check` blocks without your approval file, and a change to `predictions.py` or `pricing.py` is its own reviewed commit. Locked weeks keep the weight they were priced with.

## 5. What not to build

- A scheduler daemon, a message queue or a model registry service. Task Scheduler, the run lock and JSON files are enough for one PC.
- More model families. Twenty-four strategies have been tried; the limit is the amount of honest out-of-sample data, about 14 games a week.
- Automatic promotion of any kind.
