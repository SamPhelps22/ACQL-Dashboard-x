# Operation Sunday: experiment history

One index of every idea that has been tested, so none is rediscovered. Written 2026-11-14 from the six places the record lives. **Read this before proposing an experiment.** Add a row when an experiment closes. The hypothesis bench reads this file (`acql/training/history.py`): keep the tables' shape, one row per experiment, the id in the first column.

Where the full records are:

| Record | Holds |
|---|---|
| `data/training/journal.jsonl` | one line per training run: code commit, data fingerprint, each challenger's cards (local, not in the repo) |
| `data/training/lab/registry.jsonl` | every strategy-lab candidate ever tried, failures included (105 lines) |
| `data/training/lab/locked/` + `chain.jsonl` | the weekly locked forecasts |
| `acql/training/prereg.py` (`PLANS`), `data/training/bench.json` | tests written down before their games |
| `docs/operation-sunday-agents/experiments/<id>/` | agent experiments: record, validation, insights |
| `acql/training/*.md` | the long write-ups |

Conventions: log-loss differences are per game, positive = better than the baseline named. Ranges are 95%, clustered by week. "Midweek line" is the archive's stand-in for the Thursday deadline. Nothing below changed a pick.

## Closed: do not rerun without a new mechanism

| ID | Date | Hypothesis | Features / method | Data and timing | Baseline | Result | Checks | Verdict | Record |
|---|---|---|---|---|---|---|---|---|---|
| training-run-1 | 2026-10-12 | A taught recipe beats Deadeye's rule | ridge on the line's error, ridge by model, weighted crowd, trained nudge, share chosen on the past | 6,865 games 1999-2026, walk-forward by season; updated, midweek and opening lines | Deadeye; betting line | none distinguishable; share the past chose was 0% in 23 of 25 seasons | leak check sealed; 2024-26 held back | no challenger | `data/training/latest/report.md`; rerun weekly (latest 2026-11-13) |
| home-underdogs | 2026-10-14 | Outside "home underdog" betting patterns hold on our seasons | counts only, nothing fitted | closing lines 1999-2026, Sunday games (and every day) | break-even 52.4% | all home underdogs covered 51.0% (1015-977-54); the paper's September edge (57.5% in 2010-19) was 51.9% since | seasons since the paper kept apart | no usable pattern | `data/training/patterns/home-underdogs.md` |
| edge-decay | 2026-10-14 | The models' gap from the line survives to the deadline | slope of result on the gap at each line timing | archive | zero slope | open-to-close slope +0.21; against midweek/updated/closing lines nothing is left; 47.5% against the close in 2018-26 | model numbers carry no clock: an upper bound | the market absorbs it | `training/decay.py` |
| devig | 2026-10-14 | One way of removing the bookmaker's margin is more accurate | proportional, additive, power, Shin | 5,359 games with closing moneylines, 2006-2026 | proportional (in use) | the others are within 0.00012 a game, every range takes in zero | 2,000 resamples of whole seasons | keep proportional | `data/training/patterns/margin-removal.md` |
| feature-value | 2026-10-14 | A football fact adds to the line | each fact alone on top of the line, walked forward | archive, three timings | line only | **not verified today**: the module and its tests exist, but no kept output was found on this PC | - | rerun `python -m acql.training features` before citing | `training/featurevalue.py` |
| calibration-audit | 2026-10-18 | Deadeye's chances are miscalibrated (the ESPN SD error) | curve width, recalibration | archive, 2024-26 held out | current curve | calibrated (slope 0.95-1.05); no alternative beat it held out | held-out seasons | no change; two leads registered (below) | `training/CALIBRATION_AUDIT.md` |
| pfm-shadow | 2026-10-18, running | PFM ratings add to Deadeye | Deadeye + PFM blends | weekly snapshots from 2026 week 7 | Deadeye | inconclusive (first cut 41 games, -0.0037, range -0.0225 to +0.0245); taught weight negative | pulls time-stamped | keep in shadow | `training/PFM_AUDIT.md`, `data/training/pfm/report.md` |
| weather | 2026-10-18 | Wind, temperature or roof adds to the closing spread | spread + wind, cold, heat, outdoor | nflverse, each season 2006-2025 predicted from the seasons before it (5,179 games) | closing spread alone, log loss 0.6084 | spread + all weather 0.6101 (worse); spread + wind 0.6086. Rain and snow not tested (no data) | walk-forward by season | do not add weather | `training/WEATHER_FINDINGS.md` |
| rest-byes | 2026-10-23 | Rest days, short weeks, byes | nflverse rest | 1999-2025 | closing line | away-off-bye -1.1 (se 0.7): nothing | era split | closed | memory note 2026-10-23 |
| injuries-qb | 2026-10-23 | Quarterback or injury news is where Deadeye misses | final-report statuses, starter changes | 2013-2022 midweek (2,584 games); 2023+ left unseen | Deadeye | not where it misses; only "questionable then sat" moves the line after midweek (1.55 pts, 57 team-games) | statuses are Friday's: upper bound | evidence wording only | memory note 2026-10-23 |
| travel-surface | 2026-10-23 | Travel distance, time zones, surface | nflverse | 1999-2022; 2023-25 opened **once** as holdout | closing line, Deadeye | travel nothing; surface lead (gap 0.8) came out -0.77 on the holdout | pre-registered sign | rejected | memory note 2026-10-23 |
| tracking-stats | 2026-10-23 | Season-to-date CPOE, RYOE, separation, YAC over expected | nflverse NGS | 2016-2022, weeks 4+ | closing line, Deadeye | every slope within 1 se of zero | 2023+ unused | closed | memory note 2026-10-23 |
| spreadspoke-1979 | 2026-10-23 | The curve overrates favourites (independent era) | win chance at the archive line | Kaggle lines 1979-98 (6,945 games) | curve | favourites win 2.8 pts (se 0.5) less than the curve says; a 0.65-point correction holds out on 1999-2025 | era never fitted on | fixes shown chances, flips 2 of 94 picks, no gain: no change. Straight-up games already use the moneyline | memory note 2026-10-23 |
| strategy-lab-1 | 2026-10-23 | Any of 24+ strategies beats Deadeye at the midweek line | market, Deadeye, Elo x4, scoring model x3, 7 logistics, LightGBM x2, XGBoost, 2 averages, 3 stacks | dev 2018-22 (1,305 games), test 2023-26 (863), frozen before scoring | Deadeye, market | best on dev (stack, +0.0021) was clearly worse on test (-0.0043, -0.0077 to -0.0009); Elo and scoring model clearly worse alone | leak check (2,163 games), Holm over every candidate, test opened twice | nothing nominated | `training/STRATEGY_LAB.md`, registry |
| meta-learner-midweek-holdout-20261023 | 2026-10-23 | The stack of market, Deadeye, Elo, scoring is better | as above | as above | Deadeye | rejected on holdout | independent validation record | rejected | `experiments/meta-learner-midweek-holdout-20261023/` |
| 2026-10-31-calibration-favourite-strength | 2026-10-31 | A per-favourite-size recalibration improves the chances | binned recalibration | archive | Deadeye | rejected and reproduced | independent validation | rejected; do not rerun per-bin corrections | `experiments/2026-10-31-calibration-favourite-strength/` |
| acql-lined-games-1 | 2026-11-14 | Under the commissioner's line habit, a heavy favourite is credited less than half the time, in every era, and the curve says so | none fitted: base rates under `backtest.pool_line` | 1999-2025; opening 2,024 / midweek 1,143 / updated 2,414 / closing 2,373 lined games | 50%; the curve | favourite credited 46.9-48.3% (se 0.9-1.4) at every timing and era; curve says 47.8-47.9%. Stale line (posted off the open, picked on midweek, 1,081 games): app rule 53.3% (se 1.5), always-underdog 51.3%, always-favourite 48.7% | eras apart; week-clustered errors; pool line simulated from a habit measured on 33 real games | confirmed; the pick rule already does this: no change | `docs/audit-2026-11-14/ACQL_OPTIMIZATION_REPORT.md`, `scripts/lined_history.py` |

## Running: judged only on games not yet played when written

| ID | Registered | Rule | Decision rule | State |
|---|---|---|---|---|
| strategy-lab-2 locked weeks | 2026-10-23 | 6 frozen finalists per track (probability, ACQL) priced each week before the deadline | 150+ games over 10+ weeks, better than Deadeye after Holm, plus the track's other gates | **1 week locked (week 9, 15 games).** Weeks 8 and 10 were not locked (the job ran after the deadline or not at all). From week 11 a week may also have an early lock, written by the night run on deadline day; the main lock is scored when there is one, otherwise the early one (rule fixed 2026-11-15, before week 11 was played) |
| home-lean-1 | 2026-10-20 | Every game: Deadeye's margin 1 point toward the road side | 150 games, better by 0.010 with range clear of zero | 52 games (2026-11-15), +0.0115 (-0.0072 to +0.0301): about 8 more weeks at this pace |
| small-favourites-1 | 2026-10-20 | Favourites under 3 points: 1.5 points toward the underdog | same | 9 games (2026-11-15): about 63 more weeks at this pace. New tests like it are now refused at registration |
| Deadeye's saved record | from week 5 | the card saved before each lock, against the market line it used | Model Lab rule (150 games, 0.010) | 80 games (2026-11-15): Deadeye -0.0064 (-0.0138 to +0.0009) on the ACQL track, no longer clear of zero; picks 47 v 49 |
| PFM shadow | 2026-10-18 | see above | 150 earlier test games | running |
| acql-lined-games-2 | 2026-11-15 | Does the app's rule beat always-underdog on real pool lines? | read at 100 real lined games, no claim before | standing count (`pool/linedgames.count`, Leverage page): 41 games, favourite credited 15, rule right 25, underdog 26 |
| acql-week-winner-1 | 2026-11-15 | What has each card (yours, Deadeye's, the long shot) actually won? | descriptive until 17 record weeks | `pool/cardrecord.py`, Report card page: 5 record weeks, too few to read |
| market-only-1 [02893be7b339] | 2026-11-15, on Sam's yes | Every game: the betting line's own margin, none of the models' share | 150 games, better than Deadeye by 0.010 with the range clear of zero (the Model Lab's rule) | 0 games: judged from week 11 only. Weeks 5-10 raised the idea, so they are not its test. At about 14 games a week it reaches 150 near week 21, after the regular season |

## Proposed, not started

| ID | Question | Why it is worth one run |
|---|---|---|
| acql-crowd-1 | Is the pool's favourite share on lined games predictable? | It sets the value of every contrarian pick |

## Leads that are settled and should not be raised again

- Width of the margin curve, the SD/variance question, ESPN's error: settled by the calibration audit.
- Elo, points-for/against models, and stacks of them: redundant with the line.
- Unconstrained ensembles and broad feature sweeps: the one that looked best was the clearest failure out of sample.
- Weather, rest, byes, travel, surface, tracking stats, non-quarterback injuries: tested, nothing.
- Per-bin favourite recalibration: rejected twice.
