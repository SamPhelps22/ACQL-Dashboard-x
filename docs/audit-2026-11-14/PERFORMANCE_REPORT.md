# Performance report

Measured 2026-11-14 and 15 on this PC, on a scratch copy of the database. Nothing was published. No speed change was made in this audit: nothing measured was slow enough to justify touching working code.

## 1. Measurements

| Measure | Result | October (2026-10-24) |
|---|---|---|
| `import acql.ui.app` (warm, 3 runs) | 1.56 / 1.61 / 1.63 s | 1.57-1.65 s |
| `import acql.headless` | 0.40-0.43 s | - |
| `import acql.training.strategylab` | 1.15-1.17 s | - |
| `import acql.feeds.poolsite` (runs every 15 minutes) | 0.19-0.21 s | - |
| Offline season load, 15 spreadsheets, 11 weeks | **0.91 s first, 0.49-0.52 s after** | 1.28 s |
| Price one week (14 games) | 0.095 s first, 0.003 s again | - |
| Grade the season (137 picks, every week re-priced) | 0.32 s first, 0.05 s again | - |
| `acql.checks.run_all()` (8 checks) | 0.23 s | 0.17 s |
| Website build (`poolpage.site`) | 5.0 s | - |
| Website page | 1,048 KB; **261 KB gzipped**. Code 766 KB, the season's data 282 KB | 447 KB of code |
| Weekly replays beside the page | 9 files, 26-32 KB each, fetched only when a week is opened | - |
| Daily job, start to finish | 91-96 s (log) | - |
| Full training run | 1,410 s (`verdict.json`) | - |
| Strategy lab run | 62-137 s (its own reports) | - |
| Whole test set, 30 steps | 322 s before, 257 s after | 591 tests in about 4 minutes |

**A correction.** The first version of the project audit gave the season load as 3.7 s and called it worth profiling. That figure was taken with memory tracing switched on, which slows Python several times over. Timed plainly it is half a second, faster than October. The peak memory figure from that run (29 MB for a load) stands.

## 2. Where the time goes

### Season load (profiled)

| Part | Share of the load |
|---|---:|
| `openpyxl` reading `.xlsx` files (6 opens of 3 files) | 52% |
| `xlrd` reading `.xls` files (19 opens of 12 files) | 15% |
| Everything else (merge, pick sheets, grading, lines) | 33% |

Every spreadsheet is opened twice: once by `sources/discovery.classify` to see what it is, and again by the parser. Handing the opened workbook from the first step to the second would cut the load by an estimated quarter. At half a second, on a worker thread, it is not worth the risk today. It becomes worth it if the season load ever reaches the window thread or the folder grows to several seasons of files.

### Website page

The page is 261 KB over the wire. The code is three quarters of it and grew by about 320 KB since October with the league modes, Explain This, the Rulebook, Power Rankings and the Connection Map. The season's data will keep growing by about 30 KB a week. Nothing needs doing this season; if the page passes about 400 KB gzipped, the first step is to load the league modes only when one is opened, as the replays already are.

### Training

A full run takes 23 minutes. Until today three could run at once. With the lock added in this audit the weekly cost is one run. The run is single-process; the walk-forward seasons are independent and could run side by side, but a weekly 23-minute job at night has nobody waiting for it.

### Scheduled jobs

| Job | Runs | Cost each | Note |
|---|---|---|---|
| Pool files | 96 a day | about 0.2 s of import, online only when due | fine |
| Game-day poll | 90 a game day | "gone in a second" unless a game is on; then 50-70 s with a publish | fine |
| Daily | 1 | 91-96 s | fine |

The log's "snapshot not uploaded" line was written 314 times in three weeks. Each was a full pack of the database (a copy, a VACUUM, a scan) thrown away. That waste ended with the fix.

## 3. Memory, CPU, database

- A season load peaks at 29 MB of Python objects. The database is 3.7 MB with 394 documents in 44 kinds; the store caches each kind until something writes (`store._CACHE`).
- The planner's simulation (20,000 weeks, 34 coaches) uses single-precision arrays and is cached by its inputs (`weekplan._plan`, `lru_cache`).
- Pricing, the margin curve and the weight fit are each cached on what they rest on (`analytics._at_least`, `pricing._WEIGHT_CACHE`, kept in the database between starts).
- No query is slow: the store is one indexed table read a kind at a time.

## 4. Opportunities, in order of value

| # | Opportunity | Gain | Effort | Risk | Verdict |
|---|---|---|---|---|---|
| 1 | Open each spreadsheet once per load | about a quarter of a 0.5 s load | M | low, with an output fingerprint | Not now |
| 2 | Load the league modes' code on first use | an estimated 30 KB gzipped off the first page view (not measured) | M | the public site: mock-up first | Not now |
| 3 | Walk-forward seasons in parallel | training 23 min to perhaps 8 | M | reproducibility must be re-proved | Not now: nobody waits for it |
| 4 | Overnight research run at low priority | no slowdown if the PC is in use | S | none | Part of the overnight plan |
| 5 | Stop the daily job fetching week N+1 lines on the Saturday of week N | 3 odds requests a day | S | changes what "opening line" the app records | Your call: it may be deliberate |

## 5. What the October audits already fixed (not re-measured)

Deadeye Picks first open (planner valued each card's field 71 times: 21.3 s to 2.8 s), Readiness (subprocess calls on the window thread: 1.2 s to 0.04 s), charts drawn while hidden, and pre-warming of the Deadeye pages. The page-by-page desktop timings were not repeated in this audit.
