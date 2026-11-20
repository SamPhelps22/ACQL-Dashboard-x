# New ideas: 30, ranked

Audit date 2026-11-14. Each idea builds on code that exists. None changes a pick without your approval, and none adds a dependency.

Effort: **S** under a day, **M** one to three days, **L** a week or more. Priority: **P1** do next, **P2** soon, **P3** when there is time, **P4** only if asked.
"Exists" in the data column means the data is already stored on this PC.

## The ranking

Ordered by expected value for the effort.

| Rank | Idea | Effort | Priority |
|---:|---|---|---|
| 1 | 21. A second, earlier Thursday lock (**built 2026-11-15**) | S-M | P1 |
| 2 | 23. Job health on the Readiness page (late runs, refused uploads) (**built 2026-11-15**) | S | P1 |
| 3 | 4. Market-only as a named, pre-registered candidate | S | P1 |
| 4 | 11. What each card has actually won (**built 2026-11-15**) | S | P1 |
| 5 | 12. The lined-game board (**built 2026-11-15**) | S | P1 |
| 6 | 16. Overnight run with a morning report | M | P1 |
| 7 | 17. The experiment history as data the lab reads (**built 2026-11-15**) | S | P2 |
| 8 | 18. Sample-size gate on new tests (**built 2026-11-15**) | S | P2 |
| 9 | 1. Disagreement ledger (**built 2026-11-15**) | S | P2 |
| 10 | 26. Model comparison centre (**built 2026-11-15**, Model Lab > Long run) | M | P2 |
| 11 | 13. Slate difficulty and expected top score | S | P2 |
| 12 | 22. Thursday-to-kickoff line movement report (**largely exists**: `model/closing.py`, the Model Lab's closing-line value card) | S | P2 |
| 13 | 27. Weekly intelligence briefing, one page | S | P2 |
| 14 | 14. Crowd model report card (**already existed**: `pool/crowdcard.py`, on Insights - missed by this list) | S | P2 |
| 15 | 24. Source validation at intake, shown | S-M | P2 |
| 16 | 9. Site pool numbers from Python | M | P2 |
| 17 | 15. Season-race planner modes | M | P3 |
| 18 | 28. Research lab page in the dashboard | M | P3 |
| 19 | 2. Calibration on locked weeks, live | S | P3 |
| 20 | 19. Anomaly detection on the history | S | P3 |
| 21 | 29. Season explorer | M | P3 |
| 22 | 5. Quarterback-questionable flag as a tracked signal | S | P3 |
| 23 | 20. Automatic changed-sides report | S | P3 |
| 24 | 25. Archive freshness and a one-click refresh | S | P3 |
| 25 | 30. Matchup breakdown: the margin's arithmetic on one card | M | P3 |
| 26 | 3. Uncertainty words on every comparison | S | P3 |
| 27 | 6. Dynamic team ratings from the market | M | P4 |
| 28 | 7. Injury impact tracking | M | P4 |
| 29 | 8. Rain and snow | M | P4 |
| 30 | 10. Opponent profiles | M | P4 |

## Prediction intelligence

| # | Idea | What it does | Why it matters | How | Data | Effort | Benefit | Risk |
|---|---|---|---|---|---|---|---|---|
| 1 | Disagreement ledger | Lists every game where Deadeye and the market-only card took different sides, with the outcome | These are the only games where the model share matters: 6 of 137 this season | A table on the Model Lab from `pricing.price_week` at share 0 and share 0.25; kept each week at the lock | Exists | S | Shows what the models are worth in picks, not log loss | None: read-only |
| 2 | Calibration on locked weeks | The calibration chart restricted to cards saved before the lock, with a "too few to judge" mark under 150 games | The season chart mixes rebuilt weeks with real ones | Filter `CalibrationChart`'s entries by `record.card_status` | Exists | S | An honest chart | Small sample for months |
| 3 | Uncertainty words on every comparison | Each "Deadeye v market" or "you v the card" figure carries its range or "cannot be told apart" | A 44 v 46 record reads as a result; it is not one | Reuse `journal.Fragility` and the training ground's reading strings | Exists | S | Stops over-reading | None |
| 4 | Market-only as a named candidate | Registers "share 0" with its decision rule written before more games are played | It is the simplest model that has been ahead, in the saved record and the long archive | One entry in `prereg.PLANS` scored on the saved record; decision at 150 games | Exists | S | Settles the one open model question this season | None until you decide |
| 5 | Quarterback-questionable signal, tracked | Counts, each week, starters listed questionable at the deadline and what happened | The only injury pocket that moved the line after midweek (1.55 points, 57 team-games) | `model/known.py` already freezes the injury report; add a weekly tally | Exists from week 6 | S | Builds the sample a future test needs | Small numbers |
| 6 | Dynamic team ratings from the market | Team strength solved from every posted line, updated weekly | Feeds the suicide planner's later weeks, which now use the dashboard's own ratings | `model/power.py` has a start; fit ratings to stored lines by least squares | Exists | M | Better later-week suicide picks | Redundant with the line for this week's picks |
| 7 | Injury impact tracking | Line movement after each injury report, by position | Would show whether any position besides quarterback moves a line | Join `feeds/injuries` snapshots to `feeds/odds` history | Exists from week 6 | M | Low: earlier study found about 0.15 points a player | Sample too small this season |
| 8 | Rain and snow | Adds precipitation to the weather evidence | The one weather factor never tested | A historical weather source | **A download: needs your yes** | M | Low: wind and temperature added nothing | New dependency on a source |
| 9 | Site pool numbers from Python | The website shows Big Loser and "can still win" numbers worked out in Python | The rules exist twice (Python and JavaScript); a fix in one does not reach the other | Put the numbers in the page's data; JavaScript only applies live scores | Exists | M | One rule source | The site is public: mock-up first |
| 10 | Opponent profiles | Each coach's tendencies: favourites, home sides, how often with the crowd | Leverage against a named rival late in the season | `pool/patterns.py`, `pool/crowd.py` | Exists | M | Useful in the last four weeks | Reads as personal if shown publicly: desktop only |

## ACQL optimisation

| # | Idea | What it does | Why it matters | How | Data | Effort | Benefit | Risk |
|---|---|---|---|---|---|---|---|---|
| 11 | What each card has actually won | Week by week: your card, the likeliest card and the win-the-week card, in wins, place and pot | The planner's 3.5% claim rests on simulation; nothing shows the real result | `model/ghost.py` scores a card as a coach; run it for all three kept cards | Exists from week 5 | S | Answers "which card should I hand in" with results | 5 weeks so far: label it |
| 12 | The lined-game board | For each lined game: pool line, market now, gap, cover chance, the pool's share on the favourite | The pool's one structural edge, on one screen | A table on This Week from `pricing.price` and `crowd_share` | Exists | S | The highest-leverage decisions made obvious | None |
| 13 | Slate difficulty and expected top score | Before the deadline: expected wins for a good card, and the score likely to win the week | Tells you whether the week will be won by picking favourites or by upsets | `analytics.slate_outlook` plus the planner's simulated field | Exists | S | Sets how many games to flip | None |
| 14 | Crowd model report card | How close the predicted pool split was to the real sheet, every week | The planner is only as good as its picture of the field before the sheet arrives | Compare `crowd.guess` with `picks.load` after the lock | Exists | S | Trust, or a fix, for the planner | None |
| 15 | Season-race planner modes | "Protect a lead", "chase", "win this week" as explicit choices that change the card | Weekly money and season place want different cards | `pool/leverage.py` already values each pick against a rival; expose it as a mode | Exists | M | Fits the card to your standing | More choices to explain |

## Research automation

| # | Idea | What it does | Why it matters | How | Data | Effort | Benefit | Risk |
|---|---|---|---|---|---|---|---|---|
| 16 | Overnight run with a morning report | One scheduled run a week that trains, scores every record and emails one page | The lab runs, but its results reach nobody unless the Model Lab is opened | `python -m acql.training overnight` (see the research roadmap) | Exists | M | The lab becomes something you read on Friday morning | An email a week: yours only |
| 17 | The history as data | The bench and the agents read the experiment history before proposing | Today the bench knows four hard-coded findings | `experiment-history.json`; `bench._facts()` reads it | Written today as a document | S | No rediscovered ideas | None |
| 18 | Sample-size gate | Refuses or flags a test that cannot reach its sample in a season | `small-favourites-1` needs about 70 more weeks | Games a week in the group, from the archive, at `bench.approve` | Exists | S | No dead tests | None |
| 19 | Anomaly detection | Flags weeks where results, lines or the pool behaved far outside history | A data fault and a real surprise look the same until checked | z-scores on weekly favourite rate, cover rate, pool split, against the archive | Exists | S | Catches bad data before it is scored | False alarms |
| 20 | Changed-sides report | For every challenger, the games where it and Deadeye differed, kept as a file each run | The run already writes three such CSVs; nothing reads them | Summarise `changed-sides-*.csv` in the report | Exists | S | Shows where a challenger would matter | None |

## Data intelligence

| # | Idea | What it does | Why it matters | How | Data | Effort | Benefit | Risk |
|---|---|---|---|---|---|---|---|---|
| 21 | A second, earlier Thursday lock | The 3 am job writes an early lock; the midday job writes the main one when the PC is awake | Two of three weeks went unlocked; without locks nothing can ever be validated | `lablocks.py`, same chain, rule fixed in advance | Exists | S-M | The out-of-sample record triples its rate | A protocol change: start from a named week |
| 22 | Thursday-to-kickoff movement | For each game: the line at the lock and at kickoff, and whether the move was toward your side | Shows what the deadline costs and whether late news mattered | `model/closing.py` stores both | Exists | S | Explains losses that were not model errors | None |
| 23 | Job health on Readiness | Each scheduled job's intended time, actual time, and result; snapshot upload age; lock written or missed | Every operational fault in this audit was in the log for weeks and on no screen | `readiness.py` rows from the store and Task Scheduler (off the window thread, as now) | Exists | S | The next 314-times failure is seen on day one | None |
| 24 | Source validation at intake | One line per source per run: rows read, rows refused and why, newest timestamp | `predictions.refusal` and `data.check` already refuse bad files; the reasons are only in logs | Extend `sourcehealth.record` | Exists | S-M | Provenance on a page | None |
| 25 | Archive freshness and refresh | Shows the age of each local archive with a "refresh" button that asks first | `nfl26.csv` is five weeks old, nflverse games three | The fetchers exist (`training fetch --refresh`) | **A download each time: asks** | S | Current-season research data stays current | Network use: your call each time |

## Dashboard

| # | Idea | What it does | Why it matters | How | Data | Effort | Benefit | Risk |
|---|---|---|---|---|---|---|---|---|
| 26 | Model comparison centre | One page: Deadeye, market only, each challenger, on the saved record and the locked record, both objectives apart | The numbers exist in four files and three pages | A view over `record/latest.json`, `verdict.json`, the lab's judged locks | Exists | M | One place to answer "is the model working" | Must keep the two objectives visibly apart |
| 27 | Weekly intelligence briefing | One page before the deadline: the slate, the lined games, flips worth making, what changed since Tuesday | The information is spread over This Week, Leverage and the scouting window | Compose from existing page data; the Sunday brief email is a model | Exists | S | The page you open on Thursday | None |
| 28 | Research lab page | Experiment history, running tests with progress bars to their sample, the queue | The lab is invisible unless you read files | Read-only view over the history and `prereg/latest.json` | Exists | M | Makes the research legible | None |
| 29 | Season explorer | Any past week as it stood at its deadline, beside what happened | `model/deadline.py` already builds this view | Give it a week slider and a season summary | Exists | M | History you can browse | Rebuilt weeks must stay labelled |
| 30 | Matchup breakdown | One card showing how a margin was made: line, moneyline, model nudge, widening | `model/waterfall.py` already computes the steps | A chart for the steps on the game's card | Exists | M | Explains any pick in one look | None |

## Deliberately not proposed

More model families, a database server, a web framework for the site, a confidence-points optimiser (ACQL has no confidence points), and anything that fetches odds more often (500 requests a month, 434 left).
