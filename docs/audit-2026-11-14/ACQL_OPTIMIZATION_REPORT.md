# ACQL pool optimisation report

Audit date 2026-11-14. Pool performance is reported here on its own. It is not combined with probability accuracy, which is in [PREDICTION_ENGINE_AUDIT.md](PREDICTION_ENGINE_AUDIT.md).

Scripts and the archive result file are in [scripts/](scripts/). Both scripts read a scratch copy of the database and write nothing to the project.

## 1. The rules, as the code enforces them (verified, not changed)

| Rule | Where | Checked against |
|---|---|---|
| One win for each pick the pool credits | `pool/standings.py` | the commissioner's graded sheets |
| A favourite of 6.5 or more carries a pool line; it must win by at least the line; a win by exactly the line goes to the favourite | `analytics.line_need`, `feeds/results.credited` | graded 2025 week 15 sheet (49ers by 13, won 37-24, credited) |
| A week's total = regular wins + Big Loser points (up to 3) | `pool/standings.py` | `stats.xls` |
| Only the week's top score is paid: each coach pays what they fell short | `pool/standings.py` | `stats.xls` -PTS/+PTS |
| Season standings by total wins | `stats.xls` is the authority | `pool/rulings.py` for weeks 3-4 |

ACQL has no confidence points. Each game is one decision: which side. A probability matters only through the side it picks, and through how the rest of the pool has picked.

The scoring code was not touched. The analysis below grades every card with `Game.winner`, which already has the pool line applied.

## 2. This season so far (measured)

137 decided games: weeks 1 to 9 and one game of week 10. 35 coaches.

| Card | Right | Rate |
|---|---:|---:|
| Deadeye's kept card | 88 | 64.2% |
| Market only (same curve, no models) | 87 | 63.5% |
| **Phelpy (your sheet)** | **82** | **59.9%** |
| Always the favourite (pool favourite on lined games) | 77 | 56.2% |
| The pool's majority side | 75 | 54.7% |
| Average coach (regular wins, weeks 1-9) | 73.8 of 136 | 54.2% |

Your weekly places: 1, 12, 20, 11, 4, 2, 3, 28, 2.

**The headline gap is not a clean comparison.** Deadeye's cards for weeks 1 to 3 were rebuilt afterwards and week 4's was saved late. Split by that:

| Weeks | Games | Phelpy | Deadeye's card | Market only | Pool majority |
|---|---:|---:|---:|---:|---:|
| 5-9 (card saved before the lock) | 72 | **46** | 44 | **46** | 42 |
| 1-4 (card rebuilt or saved late) | 64 | 36 | 44 | 41 | 33 |

On the weeks with a real record, you have out-picked Deadeye's card by two and tied the market. The six-pick season gap comes entirely from weeks whose card was made with the lines typed in afterwards. The statement "overrides cost picks" is not supported on the record weeks.

## 3. Heavy favourites: the pool's one structural edge

### 3a. This season (measured, 41 lined games)

- Every pool line is a whole number from 7 to 13.
- The pool line sits at or above the market spread: mean gap -0.57 points; the line was a point or more above the market in 15 games, and a point or more below it in 1.
- The market's own chance that the favourite is credited averaged **48.2%**.
- **The pool put 70.3% of its picks on the favourite.**
- The favourite was credited in **15 of 41 (36.6%)**. Against the market's expectation of 19.8 that is 1.5 standard errors low: partly luck.

| Rule on lined games | Right of 41 |
|---|---:|
| Always the underdog | 26 |
| Deadeye's card (took the favourite 12 times) | 26 |
| Market side (cover chance on the pool line) | 25 |
| Phelpy (took the favourite 29 times) | 21 |
| The pool's majority | 16 |
| Always the favourite | 15 |

On the record weeks only (5 to 9, 21 lined games) you were 12 right and Deadeye 10: week 9's five favourites all covered. Forty-one games cannot settle anything, so the long record was checked.

### 3b. Experiment `acql-lined-games-1` (measured today)

**Hypothesis, written before running:** with the pool line set by the commissioner's measured habit (the next whole number above the spread, for favourites of 6.5 or more; `backtest.pool_line`), the favourite is credited in fewer than half of lined games, in every era, and the app's margin curve predicts that rate.

**Data:** the season archives and nflverse results the training ground already reads, 1999 to 2025, after its own checks. No model is fitted, so there is nothing to leak. Eras are reported apart. Standard errors are clustered by week.

| Line used to set the pool line | Lined games | Favourite credited | Curve says |
|---|---:|---:|---:|
| Opening | 2,024 | 48.3% (se 1.0) | 47.9% |
| Midweek (nearest the deadline; 2013 on) | 1,143 | 47.8% (se 1.4) | 47.9% |
| Updated | 2,414 | 46.9% (se 0.9) | 47.8% |
| Closing | 2,373 | 47.1% (se 1.0) | 47.9% |

By era on the updated line: 45.5% (1999-2009), 48.7% (2010-2017), 47.2% (2018-2025). The favourite won these games outright 78% of the time, and won by exactly the line in about 3%.

By spread size (updated line): 6.5-7.5 46.0%, 8-10 46.2%, 10.5-13.5 50.1%, 14+ 47.6%. A whole-number spread (line = spread + 1) is credited less often than a half-point spread (rounded up): 46.0% against 47.9%.

**A stale pool line.** The commissioner posts the line early and the market keeps moving. With the pool line set from the *opening* line and the side chosen on the *midweek* line (1,081 lined games, 2013-2025):

| Rule | Credited picks |
|---|---:|
| Always the favourite | 48.7% (se 1.5) |
| Always the underdog | 51.3% |
| The app's rule (cover chance of the pool line on the newer market number) | **53.3% (se 1.5)**, taking the favourite 31.5% of the time |

The rule was ahead of always-underdog in both eras (50.6% v 49.6% in 2013-2017, 54.9% v 52.4% in 2018-2025).

**Result.** The hypothesis holds. The favourite is credited about 47 to 48% of the time in every era and at every line timing, and the curve prices it within a standard error. The underdog is the percentage side by 2 to 3 points a game, and following the market's movement against the posted line adds about 2 more.

**Limits.** The pool line is simulated from a habit measured on 33 real lined games, not taken from real sheets. The opening line stands in for whenever the commissioner posts. The gain of the app's rule over always-underdog (2.0 points) is about one standard error: suggestive, not established.

**Recommendation.** No change to the pick logic: `analytics.predict_margin` already does exactly this. The finding is about how the edge is used.

### 3c. What it is worth

About 4.6 games a week carry a line (41 in 9 weeks).

- **Season wins.** The average coach, 70% on the favourite, is right about 49.5% on lined games. The app's rule is right about 53%. That is about +0.17 wins a week, roughly +3 over a season. Small, but it is the only repeatable source of extra wins found in this audit.
- **Winning the week.** This is where it matters. Only the top score is paid, and on a lined game 70% of the pool is on a side that is credited less than half the time. When the underdog is credited, a card that has it gains a game on about 24 of 34 opponents at once. `pool/weekplan.py` already prices this (each game's chance and the crowd's share), and from the first kickoff it uses the real pick sheet.

## 4. Is the best probability model the best pool strategy?

No, and the code already treats them apart.

| Objective | What maximises it | Module |
|---|---|---|
| Most wins over the season | the likelier side of every game | `analytics.predict_margin` |
| Finishing first in a week | flip the games where the crowd is heavy and the chance is close to even; measured at 3.5-3.7% first-place share against 1.3% for the likeliest card, at a cost of about one win a week | `pool/weekplan.py` |
| Catching a rival late in the season | sides the rival is not on | `pool/leverage.py` |

Season place and weekly money pull in different directions, and the right mix depends on your standing. That choice is yours and the pages show both cards. What is missing is a measured answer to "what has each card actually won" (idea 11 in [NEW_FEATURE_IDEAS.md](NEW_FEATURE_IDEAS.md)).

## 5. The other coaches (measured)

- The majority side was right 54.7% of the time, about the same as the average coach, and below the market card by 12 picks in 137.
- On lined games the pool's favourite share was between 53% and 78% every week: 74% over weeks 1-4, when favourites went 6 for 20, and still 67% over weeks 5-9.
- `pool/crowd.py` learns each game's expected split from earlier sheets, and `pricing.crowd_share` uses the real sheet once it is loaded. Both are in use.

## 6. Experiments worth running next (shadow only)

| ID | Question | Data | Stop rule |
|---|---|---|---|
| acql-lined-games-2 | Does the app's rule beat always-underdog on **real** pool lines? | every real lined game (2025 weeks 15-17, 2026 on), about 4.6 a week | report at 100 real lined games; no claim before |
| acql-week-winner-1 | What would the win-the-week card, the likeliest card and your card each have won, week by week? | saved cards, real sheets, `stats.xls` payouts | descriptive until 17 weeks |
| acql-crowd-1 | Does the pool's favourite share on a lined game depend on anything knowable (line size, home favourite, prime time)? | pick sheets | pre-register the cuts; Holm over them |
| acql-slate-1 | Do weeks with more lined games have lower top scores, and should the planner flip more games then? | sheets and `stats.xls` | descriptive |

## 6a. Built 2026-11-15: the two missing measurements

- **What each card would have won** (Report card page). Over the five weeks with a card kept before the deadline: your card 46 right, never first, -12 points; Deadeye's card 44 right, never first, -14; the long shot card 45 right, first once (week 7, 12 of 14), +164. Five weeks cannot separate them: one week's pot is bigger than every gap. Your own column reproduces the pool's payout exactly in all nine weeks.
- **The lined-game board and standing count** (Leverage page). The count is `acql-lined-games-2`, to be read at 100 real lined games; it stands at 41.
- **Where Deadeye and the line differed** (Report card page): 6 of 105 compared games, 3 right each way.

## 6b. The crowd guess before the sheet (measured 2026-11-15)

Before each week's sheet arrives, the planner, the Leverage chase card and the Big Loser crowd estimates lean on `crowd.py`'s guess of how the pool will split. Its own report card (Insights) showed it missing the real split by 14-17% a game in weeks 8-10, against 6-9% for the plain curve. The cause: before the sheet no game has a pool line, so a heavy favourite is guessed as a straight game. Graded forward (each week from the sheets before it only), weeks 2-10, 134 games:

| The learned model, given | Miss a game |
|---|---:|
| no pool lines (what it does now before the sheet) | 15.0% |
| the commissioner's usual line (next whole number above the spread, 6.5+) | **9.4%** |
| the real pool line | 9.2% |

The usual-line habit matched the sheet on whether a game was lined in 132 of 134 games. Filling it in before the sheet would remove most of the error. It changes what the long-shot and chase cards recommend, so it is your call; not changed.

## 7. Findings in one place

1. The market card, Deadeye's card and your card are within two picks of each other on the weeks with a real record. No strategy has separated itself in 72 games.
2. The pool's structural edge is the lined game: favourites are credited about 47 to 48% of the time and hold 70% of the pool's picks. The pick logic already takes the right side.
3. The gain is small for season wins (about +3) and larger for weekly firsts, where it works through the crowd.
4. The models' share did not change the pool result: 6 different picks, 3 right each way.
5. Nothing here supports changing the scoring, the pick rule, or the planner. Two measurements are missing: the rule on real pool lines, and what each card has actually won.
