NOT READY

# Weekly run - week 8 (checked 2026-10-31)

## Files
| File | Git | Import id | Result |
|---|---|---|---|
| picks week 8.xls | new (untracked) | 20261031-110812-443843 | CHECKED, 35 serious + 16 to check. All 35 roster coaches show as "missing". The 16 "new coaches" are team names (GREEN BAY, Baltimore, ..., New York Jets) plus "DEAD" and "0.8571428571428571". Detected week: None. The importer read the wrong column/layout. The cause is unconfirmed: either the file layout or the importer can't read picks cards. |
| nflpredictions week 8.csv | modified (14 lines changed) | 20261031-110814-e2a3be | REJECTED: "not a stats export or dashboard workbook". This is a line/predictions CSV, so importbench may not be the right tool for it (unconfirmed). |
| stats.xls | unchanged | - | No week 8 stats yet. Official results run through week 7. |

## Integrity
State **discrepancy**, health **91/100**, complete, through week 7 (official through 7). All 8 checks pass.
Findings:
- [confirmed/medium] The website and dashboard show different places (19). Dashboard (official) -> website: cuetop 33->31, Navygolfer 26->22, Zach N 19->18, tb 20->18, Katie A 15->12, SaleeNmd 3->2.
- [suspected/low] The standings order differs. The first difference is at row 12: dashboard DPSOG, website Debe.
- [suspected/low] Week 7: Ryan S has an official score but no pick card.
- [settled] Week 3: the recount differs from official (Regltr5 3->0). stats vs workbook week-3 wins differ for 25 coaches. Ruled 2026-10-22: follow stats.
- [settled] Week 4: the recount differs (SaleeNmd 8->0). Ruled: follow stats.
- No "Not verified as official" gate lines were printed.

## Mismatches
| Item | Value A (source) | Value B (source) | Likely cause |
|---|---|---|---|
| Places, 6 coaches | cuetop 33, Navygolfer 26, Zach N 19, tb 20, Katie A 15, SaleeNmd 3 (dashboard/official) | 31, 22, 18, 18, 12, 2 (website) | unconfirmed (the website may not use the official tie order) |
| Standings row 12 | DPSOG (dashboard) | Debe (website) | unconfirmed (probably the same tie-order issue) |
| Ryan S week 7 | official score present (stats.xls) | no pick card (picks) | unconfirmed |
| Ryan S season total (known) | 51 (total) | 47 (sum of weeks) | Not re-verified this run. The integrity totals check passes. |
| Week 3 | official (stats.xls) | recount (picks) / workbook wins, 25 coaches | settled: stats stands |
| Week 4 SaleeNmd | 8 (stats.xls) | 0 (recount) | settled: stats stands |
| Suicide alive count | 10 | 12 | still open. Integrity's survivor check passes, but I couldn't confirm which number is right. |
| Picks file coaches | 35 roster coaches (record) | 0 found; 16 team names read as coaches (picks week 8.xls) | unconfirmed (wrong layout/parse) |

## Could not check
- Week 8 scores, payouts and places: stats.xls has no week 8 yet, and the picks file did not parse.
- Suicide 10 vs 12: there is no single source I could settle it from.

## Sam's next steps
1. Do NOT approve 20261031-110812-443843. It would mark all 35 coaches missing.
2. Open `picks week 8.xls` and check it's the right file and layout. Then re-run:
   `.venv\Scripts\python.exe -m acql.pool.importbench check "picks week 8.xls"`
3. Once the stats.xls week 8 export arrives, run `importbench check "stats.xls"`. If it's clean: `.venv\Scripts\python.exe -m acql.pool.importbench approve <id> --by Sam`, then `... apply <id>`.
4. Look at the website place/tie-order mismatch before you publish. Then re-run `.venv\Scripts\python.exe -m acql.integrity run`.
