# Prediction engine audit (Deadeye)

Audit date 2026-11-14. Nothing in `acql/model` or `acql/analytics.py` was changed.
Labels: **Measured** = run today. **Read** = inspected. **Earlier** = measured in a previous study, cited, not rerun.

## 1. What the engine is (read)

Deadeye is a market model with a small nudge. For each game `model/pricing.price` does this:

1. **Base.** The market's latest home margin: a fetched Odds API line, else the Prediction Tracker file's line, else its opener. A spread typed by hand wins only while it is newer than the market number.
2. **Anchor.** A straight-up game is priced from the moneyline (the margin that wins that often) when it sits within 2.5 points of the spread. A lined game keeps the spread.
3. **Models.** The trimmed mean of the Prediction Tracker's computer models, minus the market, minus the slate's shared home lean, discounted when the line has moved against it. A share of that is added: `CONSENSUS_WEIGHT = 0.25`, scaled between 0.35x and 1.6x by how much the models agree, and refitted on earlier weeks of this season once 48 picks are graded (bounded 0.10 to 0.60, pulled toward 0.25 with the weight of 300 games).
4. **Chance.** A two-bell margin curve with key-number weights (`analytics.margin_distribution`), widened by the models' disagreement and by the game's total. On a lined game the chance is the favourite winning by at least `line_need(line)`.
5. **Lock.** From the pool's deadline (Thursday 6:30 pm local in this PC's settings; the code's default is 6:00), or the first kickoff if sooner, the week's lines, weight and card are held (`feeds/oddslock.py`, `pricing.week_weight`, `pool/cards.record_model`).

Home field, rest, division, injuries, quarterback news, weather and team ratings are not separate terms. They reach a pick only through the market line. They are shown as evidence (`model/evidence.py`) and stored each week (`model/known.py`), and every one of them has been tested as an addition to the line and failed (section 4).

## 2. Is market information used properly? (read)

Yes, with one caution.

- The market leads everywhere. The models can move a pick only on games where the market margin is close to the pool's bar.
- There is no double counting of the line: `NOT_MODELS` removes every line-shaped column (`line`, `lineopen`, `linemidweek`, the summary columns) from the model set before the consensus is taken.
- **Caution: redundancy.** The Prediction Tracker models are published early in the week. The decay study (Earlier, `training/decay.py`) found that their gap from the line is mostly closed by the market before the deadline. So the nudge mostly re-adds information the Thursday line already holds, plus noise. Section 3 measures the cost.

## 3. Model versus Deadeye versus market (measured)

Same games, same deadline, same scoring within each row. Positive = better than Deadeye. Ranges are 95%, week-clustered.

### 3a. The true record: cards saved before the lock

`python -m acql.training record --year 2026`, run today. Only weeks 5 to 10 count: weeks 1 to 3 are rebuilt and week 4 was saved late.

| Track | Games / weeks | Deadeye log loss | Market log loss | Deadeye's lead (range) | Picks right, Deadeye v market |
|---|---|---:|---:|---|---|
| ACQL (was the side credited) | 72 / 6 | 0.6433 | 0.6334 | **-0.0099 (-0.0123 to -0.0076)** | 44 v 46 |
| ACQL, week 5's mispriced games left out | 66 / 6 | 0.6526 | 0.6454 | **-0.0073 (-0.0127 to -0.0018)** | 40 v 42 |
| Probability (did the home side win) | 58 / 5 | 0.6002 | 0.5945 | -0.0057 (-0.0112 to -0.0001) | 41 v 43 |

On every cut of the saved record, the market line alone has been better than Deadeye's card, and each range excludes zero. Read this with care: six weeks give six clusters, and a range from so few clusters is narrower than it should be. It is the first cut in which the difference is not "cannot be told apart", and it points the same way as everything below.

> **Update 2026-11-15, evening.** With week 10's games graded the saved record is 80 games (ACQL track): Deadeye's lead -0.0064 (-0.0138 to +0.0009), picks 47 against the line's 49. **The range now takes in zero**, so "each range excludes zero" above no longer holds: the line is still ahead, but the two cannot be told apart. The probability track: 66 games, -0.0022 (-0.0106 to +0.0063). `market-only-1` is the test that will settle it.


### 3b. The training ground's verdict (run 2026-11-13, 1,410 s)

| Setting | Games | Line only v Deadeye at 25% | Reading |
|---|---:|---|---|
| Archive, updated line, walk-forward 2002-2026 | 6,128 | +0.0004 (-0.0005 to +0.0014) | cannot be told apart |
| Archive, seasons held back (2024-2026) | 591 | -0.0018 (-0.0044 to +0.0005) | cannot be told apart |
| This season, at the pool's deadline | 104 | +0.0023 (-0.0048 to +0.0085) | cannot be told apart; line ahead in 6 of 8 weeks |

The same run scored other shares on this season's 104 deadline games: 10% +0.0014, 20% +0.0003, 33% -0.0005, 50% -0.0033, 75% -0.0068, 100% -0.0116. The more of the models, the worse. No taught challenger (two ridge regressions, weighted crowd, trained nudge) is distinguishable from Deadeye.

### 3c. Picks this season (measured today, `scripts/acql_pool_analysis.py`)

137 decided games, weeks 1 to 9 plus one week-10 game, graded by the pool's own crediting.

| Card | All weeks | Weeks 5-9 (cards saved before the lock) | Weeks 1-4 (rebuilt or late) |
|---|---:|---:|---:|
| Market only (the same curve, no models) | 87 | 46 / 72 | 41 / 64 |
| Deadeye's kept card | 88 | 44 / 72 | 44 / 64 |
| Deadeye re-priced today | 87 | - | - |

Deadeye and the market-only card took different sides on **6 of 137 games** and split them 3-3. The model share has decided about four picks in a hundred this season, and has neither gained nor lost a pick.

### 3d. Locked lab forecasts (measured today, read-only)

One locked week (week 9, 15 games) against gates that need 150 games over 10 weeks. Nothing can be read from it yet. The chain verifies (`lab verify`).

### 3e. Earlier studies (cited, not rerun)

| Study | Result |
|---|---|
| Strategy lab 1 and 2 (2026-10-23): Elo, scoring model, 7 logistics, LightGBM, XGBoost, averages, 3 stacks | Nothing beat Deadeye or the market at the midweek line; the best development model was clearly worse on test (-0.0043) |
| Calibration audit (2026-10-18) | Curve calibrated (slope 0.95 to 1.05). Leads: favourites under 3 points overrated 2-3 points of win chance; home sides about 1 point |
| Favourite-strength recalibration (2026-10-31) | Rejected and reproduced |
| Edge decay (2026-10-14) | The models' gap from the line is closed by the market after the open; 47.5% against the close in 2018-26 |
| Opening line | Deadeye beats the *opening* line (+0.0047 held out). The pool's cards are due Thursday, so this is not usable |

## 4. Factor by factor

| Factor | In the pick? | Evidence | Verdict |
|---|---|---|---|
| Market spread, latest | Yes, the base | sections 3a-3c | Keep. It is the model |
| Moneyline for straight-up games | Yes (`_anchor`) | Spreadspoke check: the curve overrates favourites by about 2 points of win chance; the moneyline corrects it | Keep |
| Prediction Tracker consensus | Yes, 25% share | 3a-3c; decay study | **Weakness W-1** |
| Season weight refit | Yes | "Share the past would have chosen" was 0% in 23 of 25 seasons (Earlier) | Part of W-1 |
| Home field | Through the line only; the models' shared home lean is removed | Calibration audit: home sides about 1 point overrated; pre-registered test `home-lean-1` running: 44 of 150 games, +0.0102 (-0.0096 to +0.0300) | Wait for the test |
| Small favourites | Through the line and moneyline | `small-favourites-1`: 8 of 150 games | **W-3**: the test cannot finish |
| Rest, byes, short weeks | No | Nothing against the close 1999-2025 (Earlier) | Leave out |
| Division games | No (stored) | No measured effect; a `rematch` evidence card exists | Leave out |
| Injuries, quarterback changes | Evidence text only | Starter listed out is already in the midweek line. Only "questionable then sat" moves the line after midweek (1.55 points, 57 team-games) | Leave out of the pick; keep the wording |
| Weather, wind, surface, travel | Evidence text only | All tested, none beat the line; the surface lead was rejected on its holdout | Leave out |
| Offensive and defensive efficiency, tracking stats | No | Every slope within one standard error of zero against the close (Earlier) | Leave out |
| PFM ratings | Shadow only | Inconclusive; taught weight negative each week | Keep in shadow |
| Totals widening (`TOTAL_POWER`) | Yes, +/-6% of the spread of results | Fitted on 3,951 games; small | Keep |
| Disagreement widening | Yes | Calibration audit: cosmetic, rounds away | Harmless |
| Market movement | Discounts a model edge the line has moved against | Reasonable; untested on its own | Keep |
| Closing lines | Stored (`model/closing.py`), never used before the deadline | Leak checks pass | Correct |

## 5. Weaknesses

**W-1. The model share has no measured value at the deadline, and the saved record now leans against it.**
Every cut says the same thing: 0% share was the past's choice in 23 of 25 seasons; this season each larger share scores worse; the saved cards trail the market by 0.007 to 0.010 with ranges clear of zero; and the share has flipped six picks for no net gain. The Model Lab's bar for a change is 150 games and 0.010. The saved record has 72 games and reaches 150 around week 16.
*Recommendation:* no change today. Register "market only (share 0)" now as the single named candidate to be judged on the saved record when it reaches 150 games, with the decision rule written first. It is the simplest model that has ever been ahead, and switching to it removes a dependency (the Prediction Tracker download) rather than adding one. This is a proposal for Sam; nothing is switched.

**W-2. The saved card differs from the engine's own re-pricing.**
The re-priced Deadeye is 0.014 apart from the saved card on average (largest 0.286) and takes the other side on 4 of 99 games. Week 5's card priced 6 of 15 games from another game's line (before the input gate of 2026-10-20); week 4 has one such game. The gate fixed the cause. What remains is that "Deadeye's record" exists in three versions (saved card, ledger, replay) that do not agree, and pages do not all show the same one.
*Recommendation:* show the saved-before-lock record as the headline everywhere, with the replay labelled as a replay.

**W-3. A pre-registered test that cannot reach its sample.**
`small-favourites-1` needs 150 games and has 8 after four weeks. At two games a week it needs about 70 more weeks.
*Recommendation:* when registering a test, compute the weeks it needs from the group's frequency and refuse or flag one that cannot finish in a season. *Done 2026-11-15:* `bench.approve` refuses one that needs more than a season unless told `--anyway`, and every running test now shows its pace (this one: "about 71 more weeks at this pace, longer than a season").

**W-4. The locked record is not accumulating.**
One locked week of three. The lock runs only in a 12-hour window before the deadline and only from the 12:30 task, and this PC is usually asleep at 12:30 (see [PROJECT_AUDIT.md](PROJECT_AUDIT.md) A-2). Without locks there is no out-of-sample test for anything the lab proposes. *Addressed 2026-11-15:* from week 11 the night run on deadline day writes an early lock, scored only when the midday lock is missed.

**W-5. Three places hold the rule for crediting a lined game.**
`analytics.line_need`, `model/backtest.pool_line`/`credited_winner`, and the website's JavaScript. The Python ones agree (tests). The JavaScript copy is the long-standing duplication (item R-6 in the October audits), still open.

## 6. What was not found

- No leak: `training check` and both strategy-lab leak checks pass (in the test suite and in the 2026-11-13 run).
- No calibration fault in the margin curve. On 2,414 heavy-favourite games the curve says the favourite covers the pool's line 47.8% of the time, and it did 46.9% (see [ACQL_OPTIMIZATION_REPORT.md](ACQL_OPTIMIZATION_REPORT.md)).
- No sign that more features would help. Every football feature tried on top of the line has added nothing, and the one complex model that looked best in development was the clearest failure on untouched seasons.
