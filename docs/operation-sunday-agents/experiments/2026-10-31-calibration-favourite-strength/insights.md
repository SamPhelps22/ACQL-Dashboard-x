# Insights: 2026-10-31-calibration-favourite-strength

## Evidence sources and versions
- record.json (experiment, protocol favourite-strength-1, code 0302a4e, run.py sha256 a3a403c7..., results.json sha256 cf5f5dca...).
- validation.json / validation.md: **rejected**, independent, reproduced exactly (only the elapsed time differed). Dataset fingerprint 839ea7ec...
- Data: Prediction Tracker midweek archive + nflverse games, 2013-2026. 2013-15 fit-only, 2016-23 development, 2024-26 held out. Regular season only.
- Baselines: market curve in use (acql.analytics margin_distribution @0302a4e) and Deadeye as priced (CONSENSUS_WEIGHT @0302a4e). Same games for both.
- Not point-in-time: the midweek line stands in for the Thursday deadline, Deadeye inputs have no timestamps, and the lined target uses the market line instead of the real ACQL pool line.

## Validated findings (uncertainty-qualified)
1. **The correction makes held-out straight-up chances worse for the market.** Gain -0.00478 log-loss per game, 95% week-clustered CI [-0.00875, -0.00062], from 591 games, 39 weeks and 3 seasons. Brier gain -0.00189 [-0.00370, +0.00006].
2. **It is worse for Deadeye as well:** -0.00446 [-0.00804, -0.00066], same 591 games.
3. **There is no lined-target benefit.** Market: -0.00159 [-0.00547, +0.00207]. Deadeye: -0.00152 [-0.00493, +0.00174], 592 games. Development: -0.00029 [-0.00234, +0.00165], 2093 games.
4. **The development "gain" is noise.** +0.0008 [-0.00149, +0.00296] over 2084 games and 139 weeks. Even in-sample-adjacent years show no reliable bin effect.
5. Conclusion that survives validation: the uncorrected curve is not beaten by per-strength intercepts. Bin miscalibration does not carry over from one season to the next. The narrow-favourite (<3) lead from the 2026-10-18 audit is not confirmed.

## Descriptive-only patterns (held-out straight-up; not Holm-eligible; small n)
| abs(line) bin | Games | Priced | Won | Gain [CI] |
|---|---|---|---|---|
| 0-3 | 147 | 57.1% | 55.1% | +0.00019 [-0.0125, +0.0131] |
| 3-7 | 299 | 66.1% | 72.2% | -0.00633 [-0.0103, -0.0023] |
| 7-10 | 94 | 76.6% | 66.0% | -0.0035 [-0.0085, +0.0007] |
| 10+ | 51 | 85.8% | 92.2% | -0.0123 [-0.0228, -0.0001] |
- The miscalibration direction alternates between bins: favourites were underrated at 3-7, overrated at 7-10 and underrated at 10+. That looks like sampling noise, not structure. The 7-10 and 10+ bins are especially noisy (94 and 51 games over 3 seasons).
- The 2024 fitted offsets (-0.154, -0.089, +0.067, -0.189) mostly shaded favourites down. Held-out favourites at 3-7 and 10+ won more often than priced, so the correction pushed the wrong way.
- Speculation (untested): the 2024-26 favourite over-performance at 3-7 may be specific to those seasons. A bin-level fix should not be built on it.

## Unknowns and caveats
- Per-season and per-week counts within each bin are not reported in results.json, so how stable each bin is from season to season can't be checked.
- The per-bin p_boot is buggy (subset indices are applied to the full arrays). Ignore it; the bin CIs come from cal.paired and are unaffected.
- The leakage scramble check is weak (only the last season was scrambled). The design is still walk-forward, and a negative result is not weakened by this.
- The held-out seasons were already seen in the 2026-10-18 audit.
- Probability quality only. There is no evidence here about ACQL credited picks or pool payouts, and none should be inferred.
- The lined result uses the market line as a stand-in for the pool line, so it says little about the actual ACQL lined outcome.

## Suggested metrics/charts (supportable)
- Reliability chart by strength bin for 2024-26: priced vs observed with bin counts (147/299/94/51) and bootstrap error bars, labelled "market curve @0302a4e, midweek proxy". Add a second panel for 2016-23 (2084 games) to show that the sign flips. Axes 0-100% on both, with the diagonal as reference.
- Per-season fitted intercepts by bin (2016-2026) with CIs. This shows directly whether the offsets are stable. It needs a read-only rerun output that does not exist yet, so don't build it until a preregistered run produces it.
- Do not chart per-bin p_boot.

## Prioritized next hypotheses (only where tied to a validated gap)
No validated gap was found, so **no new model experiment is recommended from this result.** The family is closed. Lower-priority questions follow. Any of them that becomes a run needs a Research Lab preregistration first.
1. *Is there any persistent bin-level calibration at all?* Falsifiable: if the per-bin intercept signs agree in at least 70% of season pairs, 2016-2026, the offsets are persistent; if not, the null holds. This is descriptive and closes the question cleanly. Preregister it before computing.
2. *Pool-line parity:* once the real ACQL pool lines for past weeks are available locally, re-score the lined target against the actual pool line. Falsifiable: the lined log loss on the pool line differs from the market-line proxy by more than 0.001 per game. This is a data-parity check, not a model claim.
3. *Prospective locked-week tracking* of curve calibration for 2026 (reliability only, no correction). This builds an untouched holdout for any future calibration idea.

## Disagreement with validation
None. The rejection is reproduced and well supported. A proxy deadline cannot rescue a result that came out significantly negative.
