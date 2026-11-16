# Next phase roadmap

Written 2026-11-15. The aim of the next phase is one sentence: **make the record trustworthy and visible before adding anything.** The research code is ahead of the evidence it can collect, and the evidence was being lost to jobs that ran late with nothing on screen to say so.

Effort: **S** under a day, **M** one to three days. Each item names how it will be proved.

## Phase 0: decisions only you can make (no code)

| # | Decision | Why now | Options |
|---|---|---|---|
| 0.1 | ~~How the Thursday lock is made certain~~ | Two of three weeks were missed. Week 11's deadline is Thursday 2026-11-19, 6:30 pm | **Option A built 2026-11-15** on your "keep going". To undo it, delete nothing: stop the early lock by removing the `_early_research_lock` call in `headless.run` |
| 0.2 | Whether the card emails since 2026-10-24 arrived, and from what | The PC left them to GitHub, which had a three-week-old copy | Look at your inbox for the Tuesday-to-Thursday card emails of weeks 8 to 10 |
| 0.3 | Whether to register "market only" as a named candidate | The saved record leans against the 25% share; the rule should be written before more games are played | Yes (judged at 150 saved-record games, about week 16), or leave the weekly verdict as the only watch |
| 0.4 | Whether to refresh the research archives | `nfl26.csv` is from 2026-10-12, nflverse games from 2026-10-23 | One download now (about 0.6 MB), a standing weekly refresh, or neither |
| 0.5 | Commit and push | Everything from this audit is uncommitted, beside another session's uncommitted work | Your call; the files are listed in [PROJECT_AUDIT.md](PROJECT_AUDIT.md), section 3 |

## Phase 1: the record cannot be lost silently (about 3 days)

| # | Work | Effort | Depends on | Proof |
|---|---|---|---|---|
| 1.1 | ~~The Thursday lock~~ **done 2026-11-15** | S-M | 0.1 | 4 lock tests and 1 job test pass; rehearsed into a scratch folder. Still to see: the real early lock on Thursday 2026-11-19 at about 3 am |
| 1.2 | ~~Job health on Readiness~~ **done 2026-11-15**: "Copy for GitHub", "Research lock", "ran N h late" | S | - | 3 tests; seen on the real data (the card email and training jobs show "Ran 12 h late" and "11 h late", week 10 "never locked", the copy "Uploaded 13 min ago") |
| 1.3 | **Done 2026-11-15** on your yes. The PC sends the email itself when GitHub's copy is over a day old (debt D-5) | S | your yes: it changes who sends | Test: old upload and cloud on, `pc_should_skip` is False and says why |
| 1.4 | ~~Sample-size gate on new tests~~ **done 2026-11-15** | S | - | 2 tests: a two-a-week group is refused as needing 75 weeks; `--anyway` registers it |
| 1.5 | **Done 2026-11-15** (`training/history.py`, `python -m acql.training history`). The experiment history as data the bench reads (idea 17) | S | - | A proposal that repeats a closed experiment is refused |

## Phase 2: answer the two open questions (about 4 days, then waiting)

| # | Work | Effort | Proof |
|---|---|---|---|
| 2.1 | **Done 2026-11-15** on your yes: `market-only-1` in `prereg.PLANS`, fingerprint 02893be7b339, judged from week 11 (the weeks that raised it are not its test; it reaches 150 games around week 21). Register `market-only-1` | S | Fingerprinted plan; scored weekly on the saved record; no pick changes |
| 2.2 | **Done 2026-11-15** (`pool/cardrecord.py`, Report card page). "What each card has won": your card, the likeliest card and the win-the-week card, week by week (idea 11) | S | Reproduces the pool's own payouts for a real coach before it is trusted for a ghost card |
| 2.3 | **Done 2026-11-15** (`pool/linedgames.board`, on the Leverage page, not This Week). The lined-game board (idea 12) | S | Its cover chances equal `analytics.predict_margin`'s on every lined game of weeks 1-10 |
| 2.4 | **Running from 2026-11-15** (`linedgames.count`, shown under the board: 41 games, favourite credited 15, rule right 25). `acql-lined-games-2`: the app's rule on real pool lines, as a standing weekly count | S | Report at 100 real lined games; no claim before |
| 2.5 | **Done 2026-11-15** (`model/disagree.py`, Report card page: 6 of 105 compared games, 3 right each way). Disagreement ledger: games where Deadeye and the market differ (idea 1) | S | Matches the 6 of 137 found by hand in this audit |

These are measurements, not model changes. Each grows by one week at a time; the value is in having them running by week 12 so the season ends with an answer.

## Phase 3: the lab reports to you (about 4 days)

| # | Work | Effort | Proof |
|---|---|---|---|
| 3.1 | **Built 2026-11-15** and run once for real (6 s with the training run not due; every stage ran). Not scheduled yet. `python -m acql.training overnight`: weekly run if due, saved record, locks, pre-registered tests, one summary | M | Killed mid-run and restarted, it resumes without redoing finished stages; a second start is refused by the lock |
| 3.2 | **Scheduled 2026-11-15** on your yes: task "ACQL Overnight", Fridays 3:00 am, wake to run, `overnight --email` to the card's own address. First run Friday 2026-11-20. The summary emailed to you only, Friday morning | S | Dry run composes it offline; the recipient list is the card's own |
| 3.3 | **Done 2026-11-15** as two cards at the top of Model Lab > Long run (`model/comparison.py`), not a new page: every source on one screen, the two questions apart. Model comparison page: saved record and locked record, both objectives apart, with ranges (idea 26) | M | Every number on it equals `record/latest.json` and the judged locks |

## Phase 4: only after the season, or on evidence

- A decision on the model share, if `market-only-1` or the weekly verdict reaches the Model Lab's bar. A change to `CONSENSUS_WEIGHT` is its own reviewed commit, and locked weeks keep the weight they had.
- Website pool numbers from Python (debt D-7): mock-up first.
- The spreadsheet-opened-once load and the lazily loaded league modes, if either becomes slow.
- Season explorer, research lab page, matchup breakdown (ideas 28-30).

## What this roadmap leaves out, on purpose

New model families, new data sources, a new look. Twenty-four strategies and every feature in reach have been tested against the line and none beat it. The desktop and the website already share one set of design tokens and the graphite-and-gold look asked for. The gap is not capability. It is about 14 honest games a week, and making sure none of them is wasted.

## Measures of success for the phase

| Measure | Now | Target by week 16 |
|---|---|---|
| Weeks with a locked lab forecast | 1 of 3 | every week from 11 |
| Saved-record games | 72 | 150 (the Model Lab's bar) |
| Days a job failure goes unseen | 21 | 1 |
| Places to look for "is the model working" | 4 files, 3 pages | 1 page, 1 email |
| Real lined games counted for the app's rule | 41, not yet kept as a standing count | 70+ |
