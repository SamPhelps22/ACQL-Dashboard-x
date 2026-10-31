# Validation: 2026-10-31-calibration-favourite-strength

**Verdict: rejected (not supported).** Reproduced exactly: rerunning the pinned run.py at 0302a4e gave the same results.json, apart from elapsed time.

| Comparison (log-loss gain/game, + favours candidate) | Games / weeks | Gain [95% week-clustered CI] | Criterion |
|---|---|---|---|
| Held-out SU, market+bin vs market | 591 / 39 | -0.00478 [-0.00875, -0.00062] | 1: FAIL |
| Dev SU, market+bin vs market | 2084 / 139 | +0.00080 [-0.00149, +0.00296] | 2: point pass |
| Held-out SU, Deadeye+bin vs Deadeye | 591 / 39 | -0.00446 [-0.00804, -0.00066] | 3: FAIL |
| Held-out lined, market+bin vs market | 592 / 39 | -0.00159 [-0.00547, +0.00207] | 4: FAIL (< -0.001) |

Held-out SU Brier gain: -0.00189 [-0.00370, +0.00006]. Per-bin results (147/299/94/51 games): none favour the candidate. No bin-level claim is made.

**Parity:** same games, scoring and baselines verified. Deadline parity was **not** verified: the midweek line stands in for the Thursday deadline, Deadeye inputs have no timestamps, and the lined target uses the market line as a stand-in for the pool line. No accuracy, pick or payout claim.

**Validity notes:** the fits use earlier seasons only (leakage OK; the scramble check is weak). The per-bin p_boot values are wrong because subset indices are applied to the full arrays; they were not used in any decision. The held-out seasons had been seen before. tests/test_calibration.py: 25 passed.

**Decision:** no production change; close this family.
