"""Experiment acql-lined-games-1 (scratch, read-only): heavy favourites under the commissioner's line habit.

Hypothesis (written before running): with the pool line set by the commissioner's
measured habit (backtest.pool_line: next whole number above the spread, favourites of
6.5+), the favourite is credited in fewer than half of lined games, in every era, and
the app's margin curve predicts that rate honestly.

Data: the season archives + nflverse results the training ground already reads
(data.history, checked). Line used: each timing on its own. No model is fitted, so
there is nothing to leak; eras are reported apart to show stability.

Usage: python lined_history.py <project root> <out json>
"""
import json
import math
import sys
from pathlib import Path

root = Path(sys.argv[1])
sys.path.insert(0, str(root))

import numpy as np  # noqa: E402

from acql import analytics  # noqa: E402
from acql.model import backtest  # noqa: E402
from acql.training import data  # noqa: E402

notes = data.Notes()
hist = data.check(data.history(notes=notes), notes)
print("games:", len(hist), "seasons", int(hist["season"].min()), "-", int(hist["season"].max()))
print("columns:", [c for c in hist.columns if not c.startswith("m:")][:60])

margin_col = "actual" if "actual" in hist.columns else None
if margin_col is None:
    for c in ("margin", "home_margin"):
        if c in hist.columns:
            margin_col = c
print("margin column:", margin_col)

ERAS = (("1999-2009", 1999, 2009), ("2010-2017", 2010, 2017), ("2018-2025", 2018, 2025), ("all", 1999, 2025))
out = {}
for timing in ("opening", "midweek", "updated", "closing"):
    col = f"line_{timing}"
    if col not in hist.columns:
        continue
    frame = hist[hist[col].notna() & hist[margin_col].notna() & (hist["season"] <= 2025)]
    line = frame[col].to_numpy(dtype=float)           # home margin by the line
    actual = frame[margin_col].to_numpy(dtype=float)  # home margin, final
    season = frame["season"].to_numpy()
    week = frame["week"].to_numpy()
    rows = []
    for L, A, S, W in zip(line, actual, season, week):
        pl = backtest.pool_line(L)
        if pl is None:
            continue
        fav_margin = A if L > 0 else -A
        need = analytics.line_need(pl)
        rows.append((S, W, abs(round(L * 2) / 2), pl, fav_margin >= need, analytics.cover_chance(abs(L), need),
                     fav_margin > 0, fav_margin == need))
    arr = np.array(rows, dtype=float)
    res = {}
    print(f"\n=== line: {timing} - {len(arr)} lined games of {len(frame)} ({len(arr) / len(frame):.1%})")
    for name, lo, hi in ERAS:
        m = (arr[:, 0] >= lo) & (arr[:, 0] <= hi)
        n = int(m.sum())
        if not n:
            continue
        cred = arr[m, 4].mean()
        said = arr[m, 5].mean()
        # week-clustered standard error
        keys = (arr[m, 0] * 100 + arr[m, 1]).astype(int)
        uniq = np.unique(keys)
        per = np.array([(arr[m, 4][keys == k] - cred).sum() for k in uniq])
        se = math.sqrt((per ** 2).sum()) / n
        res[name] = {"games": n, "favourite_credited": round(float(cred), 4), "se": round(se, 4),
                     "curve_says": round(float(said), 4), "favourite_won_outright": round(float(arr[m, 6].mean()), 4),
                     "won_by_exactly_the_line": round(float(arr[m, 7].mean()), 4)}
        print(f"  {name:<10} n={n:>5}  favourite credited {cred:.3f} (se {se:.3f})  curve says {said:.3f}  "
              f"won outright {arr[m, 6].mean():.3f}  exactly the line {arr[m, 7].mean():.3f}")
    m_all = arr[:, 0] <= 2025
    for label, lo, hi in (("6.5-7.5", 6.5, 7.5), ("8-10", 8, 10), ("10.5-13.5", 10.5, 13.5), ("14+", 14, 99)):
        m = m_all & (arr[:, 2] >= lo) & (arr[:, 2] <= hi)
        if m.sum():
            res[f"spread {label}"] = {"games": int(m.sum()), "favourite_credited": round(float(arr[m, 4].mean()), 4),
                                      "curve_says": round(float(arr[m, 5].mean()), 4)}
            print(f"  spread {label:<10} n={int(m.sum()):>5}  favourite credited {arr[m, 4].mean():.3f}  "
                  f"curve says {arr[m, 5].mean():.3f}")
    # half-point vs whole-number spreads (the habit treats them differently)
    half = (arr[:, 2] * 2) % 2 == 1
    for label, m in (("half-point spread (rounded up)", half), ("whole-number spread (plus one)", ~half)):
        res[label] = {"games": int(m.sum()), "favourite_credited": round(float(arr[m, 4].mean()), 4),
                      "curve_says": round(float(arr[m, 5].mean()), 4)}
        print(f"  {label:<32} n={int(m.sum()):>5}  favourite credited {arr[m, 4].mean():.3f}  curve says {arr[m, 5].mean():.3f}")
    out[timing] = res

# A stale pool line: posted off the opening line, picked on the midweek line (the Thursday stand-in).
if {"line_opening", "line_midweek"} <= set(hist.columns):
    frame = hist[hist["line_opening"].notna() & hist["line_midweek"].notna() & hist[margin_col].notna()
                 & (hist["season"] <= 2025)]
    rows = []
    for O, M, A, S, W in zip(frame["line_opening"], frame["line_midweek"], frame[margin_col], frame["season"], frame["week"]):
        pl = backtest.pool_line(float(O))
        if pl is None:
            continue
        fav_home = O > 0
        need = analytics.line_need(pl)
        fav_final = A if fav_home else -A
        fav_now = M if fav_home else -M
        p = analytics.cover_chance(fav_now, need)
        credited = fav_final >= need
        rows.append((S, W, credited, p, (p > 0.5) == credited, fav_now - pl))
    arr = np.array(rows, dtype=float)
    n = len(arr)
    keys = (arr[:, 0] * 100 + arr[:, 1]).astype(int)

    def rate(v):
        mean = v.mean()
        per = np.array([(v[keys == k] - mean).sum() for k in np.unique(keys)])
        return mean, math.sqrt((per ** 2).sum()) / len(v)
    fav, fav_se = rate(arr[:, 2])
    rule, rule_se = rate(arr[:, 4])
    took_fav = (arr[:, 3] > 0.5).mean()
    print(f"\n=== stale line: pool line from the OPENING line, side chosen on the MIDWEEK line ({n} lined games, "
          f"{int(arr[:, 0].min())}-{int(arr[:, 0].max())})")
    print(f"  always the favourite {fav:.3f} (se {fav_se:.3f}); always the underdog {1 - fav:.3f}; "
          f"the app's rule (cover chance on the midweek line) {rule:.3f} (se {rule_se:.3f}), taking the favourite {took_fav:.1%}")
    moved = arr[:, 5]
    for label, m in (("market moved toward favourite by 1+", moved >= 0), ("line within a point", (moved < 0) & (moved > -1.5)),
                     ("market moved toward underdog", moved <= -1.5)):
        if m.sum():
            print(f"    {label:<40} n={int(m.sum()):>4} favourite credited {arr[m, 2].mean():.3f}  rule right {arr[m, 4].mean():.3f}")
    out["stale_opening_to_midweek"] = {"games": n, "always_favourite": round(float(fav), 4), "se": round(fav_se, 4),
                                       "app_rule": round(float(rule), 4), "app_rule_se": round(rule_se, 4),
                                       "rule_takes_favourite": round(float(took_fav), 4)}
    # held out by era
    for name, lo, hi in ERAS[:-1]:
        m = (arr[:, 0] >= lo) & (arr[:, 0] <= hi)
        if m.sum():
            print(f"    {name}: n={int(m.sum())} always-dog {1 - arr[m, 2].mean():.3f}  app rule {arr[m, 4].mean():.3f}")
            out["stale_opening_to_midweek"][name] = {"games": int(m.sum()), "always_underdog": round(float(1 - arr[m, 2].mean()), 4),
                                                     "app_rule": round(float(arr[m, 4].mean()), 4)}

Path(sys.argv[2]).write_text(json.dumps(out, indent=1), encoding="utf-8")
print("\nnotes:", [(i.level, i.code, i.rows) for i in notes.items][:12])
