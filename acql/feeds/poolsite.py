"""Pull the commissioner's picks.xls and stats.xls from the ACQL site.

The pool's page (users.erols.com/merpdave/ACQL2007x.html) links two Excel
files at fixed addresses on users.starpower.net. The commissioner overwrites
the same file each time, so every copy that is new is kept here under a name
that says its week and when it was posted:

    picks week 9 - Nov 05 7.06pm.xls
    picks week 9 graded - Nov 10 12.30pm.xls     (the same link, once scored)
    stats week 9 - Nov 10 12.53pm.xls

They land in data/pool-inbox/, which nothing in the app reads: the dashboard
takes any .xls in the project folder or data/ straight in, and the folder
publishes the website by itself. A file only reaches the live record when it
is moved out of the inbox (for stats.xls, through the import workbench).

What a pull does:
  * asks the server whether the file changed since the last pull
    (If-Modified-Since); if not, nothing is downloaded
  * refuses anything that isn't an Excel file (an error page, say)
  * a copy with the same bytes as the last one is not kept twice
  * a new pick sheet is read, to say which week and how many coaches
  * a new stats.xls is run through `importbench check`, which compares it
    with the record on file and applies nothing
  * every pull writes a line to data/pool-inbox/pull-log.txt, and the
    newest report to data/pool-inbox/latest.txt

When (the "ACQL Pool files" task runs --scheduled every 15 minutes; it only
goes online when something is due):
  * picks.xls at the week's first kickoff
  * stats.xls 18 hours after the week's last game ends
  * if the file isn't up yet, again every 30 minutes until it is

    python -m acql.feeds.poolsite             pull both now
    python -m acql.feeds.poolsite --only picks
    python -m acql.feeds.poolsite --scheduled only what's due
    python -m acql.feeds.poolsite --status    the inbox and the next pulls, no network
"""

from __future__ import annotations

import argparse
import email.utils
import hashlib
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from .. import config

PAGE = "http://users.erols.com/merpdave/ACQL2007x.html"
FILES = {
    "picks": "http://users.starpower.net/merpdave/ACQLx/picks.xls",
    "stats": "http://users.starpower.net/merpdave/ACQLx/stats.xls",
}
TIMEOUT = 30
#: An .xls (BIFF/OLE2) file starts with these bytes; an .xlsx is a zip.
XLS_MAGIC = b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
ZIP_MAGIC = b"PK\x03\x04"
MAX_BYTES = 20 * 1024 * 1024
STATE = "state.json"
LOG = "pull-log.txt"
LATEST = "latest.txt"


def inbox() -> Path:
    return Path(config.DATA_DIR) / "pool-inbox"


# ---- remembered state ------------------------------------------------------------------
def _load_state(folder: Path) -> dict:
    try:
        return json.loads((folder / STATE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _save_state(folder: Path, state: dict) -> None:
    config.write_atomic(folder / STATE, json.dumps(state, indent=1))


def _log(folder: Path, line: str, now: float) -> None:
    stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(now))
    try:
        with open(folder / LOG, "a", encoding="utf-8") as fh:
            fh.write(f"{stamp}  {line}\n")
    except OSError:
        pass


# ---- the download ----------------------------------------------------------------------
class PullError(Exception):
    pass


def _get(url: str, since: str | None, opener=None) -> tuple[int, bytes, str]:
    """(status, body, last_modified). 304 comes back as status 304, empty body."""
    headers = {"User-Agent": "ACQL-Dashboard (personal; checks for new pool files)"}
    if since:
        headers["If-Modified-Since"] = since
    request = urllib.request.Request(url, headers=headers)
    open_url = opener or (lambda r: urllib.request.urlopen(r, timeout=TIMEOUT))
    try:
        with open_url(request) as resp:
            body = resp.read(MAX_BYTES + 1)
            return getattr(resp, "status", 200), body, resp.headers.get("Last-Modified", "") or ""
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            return 304, b"", since or ""
        raise PullError(f"the site answered {exc.code} {exc.reason}") from exc
    except (urllib.error.URLError, OSError) as exc:
        raise PullError(f"couldn't reach the site ({getattr(exc, 'reason', exc)})") from exc


def _posted(last_modified: str, now: float) -> float:
    """When the commissioner posted it, from the server's Last-Modified."""
    try:
        return email.utils.parsedate_to_datetime(last_modified).timestamp()
    except (TypeError, ValueError, IndexError):
        return now


def _when_label(ts: float) -> str:
    t = time.localtime(ts)
    hour = t.tm_hour % 12 or 12
    return time.strftime("%b %d ", t) + f"{hour}.{t.tm_min:02d}{'am' if t.tm_hour < 12 else 'pm'}"


# ---- reading what came down -------------------------------------------------------------
def _describe_picks(path: Path) -> tuple[str, str, int | None]:
    """(name stem, one-line summary, week) for a pick sheet."""
    from ..pool import picks
    try:
        sheet = picks.read_file(path)
    except Exception as exc:  # noqa: BLE001 - reported, the file is still kept
        return "picks", f"saved, but it couldn't be read as a pick sheet: {exc}", None
    stem = f"picks week {sheet.week}" + (" graded" if sheet.graded else "")
    what = "graded sheet" if sheet.graded else "pick sheet"
    return stem, f"week {sheet.week} {what}, {len(sheet.coaches)} coaches, {len(sheet.games)} games", sheet.week


def _describe_stats(path: Path) -> tuple[str, str, int | None]:
    from ..sources.discovery import _stats_metadata
    week, season, error = _stats_metadata(path)
    if error:
        return "stats", f"saved, but it couldn't be opened: {error}", None
    stem = f"stats week {week}" if week else "stats"
    return stem, f"week {week or '?'} stats {season}".rstrip(), week


def _check_stats(path: Path) -> str:
    """Run the import workbench's check (compares, applies nothing)."""
    from ..pool import importbench
    try:
        entry = importbench.check(path)
    except Exception as exc:  # noqa: BLE001
        return f"  import check couldn't run: {exc}"
    text = importbench.report(entry)
    if entry.get("status") == "checked" and entry.get("id"):
        text += (f"\n  To make it official: python -m acql.pool.importbench approve {entry['id']} --by NAME"
                 f"\n  then: python -m acql.pool.importbench apply {entry['id']}")
    return text


def _fill_week(folder: Path, kind: str, mine: dict) -> None:
    """The week of the copy already kept, read from it if the state lacks it."""
    if mine.get("week") or not mine.get("file") or not (folder / mine["file"]).is_file():
        return
    mine["week"] = (_describe_picks if kind == "picks" else _describe_stats)(folder / mine["file"])[2]


def _unique(folder: Path, stem: str) -> Path:
    path = folder / f"{stem}.xls"
    n = 2
    while path.exists():
        path = folder / f"{stem} ({n}).xls"
        n += 1
    return path


# ---- one file --------------------------------------------------------------------------
def pull_one(kind: str, folder: Path | None = None, opener=None, now: float | None = None,
             check_stats: bool = True) -> dict:
    """Fetch one file if it changed. Returns what happened, for the report."""
    folder = folder or inbox()
    folder.mkdir(parents=True, exist_ok=True)
    now = time.time() if now is None else now
    state = _load_state(folder)
    mine = state.get(kind, {})
    result = {"kind": kind, "status": "", "file": "", "summary": "", "detail": ""}

    try:
        status, body, last_modified = _get(FILES[kind], mine.get("last_modified"), opener)
    except PullError as exc:
        result.update(status="failed", summary=str(exc))
        _log(folder, f"{kind}: FAILED - {exc}", now)
        return result

    mine["checked_at"] = now
    if status == 304:
        _fill_week(folder, kind, mine)
        result.update(status="unchanged", file=mine.get("file", ""),
                      summary=f"no change since {mine.get('last_modified') or 'the last pull'}")
    elif len(body) > MAX_BYTES:
        result.update(status="failed", summary="the file is far bigger than a pool sheet; not kept")
    elif not (body.startswith(XLS_MAGIC) or body.startswith(ZIP_MAGIC)):
        result.update(status="failed", summary="what came back isn't an Excel file (maybe an error page); not kept")
    else:
        digest = hashlib.sha256(body).hexdigest()
        mine["last_modified"] = last_modified
        if digest == mine.get("digest"):
            _fill_week(folder, kind, mine)
            result.update(status="unchanged", file=mine.get("file", ""), summary="same file as last time")
        else:
            tmp = folder / f".incoming-{kind}.xls"
            config.write_atomic_bytes(tmp, body)
            stem, summary, week = (_describe_picks if kind == "picks" else _describe_stats)(tmp)
            final = _unique(folder, f"{stem} - {_when_label(_posted(last_modified, now))}")
            tmp.replace(final)
            mine.update(digest=digest, file=final.name, saved_at=now, week=week)
            result.update(status="new", file=final.name, summary=summary)
            if kind == "stats" and check_stats:
                result["detail"] = _check_stats(final)

    state[kind] = mine
    _save_state(folder, state)
    _log(folder, f"{kind}: {result['status']} - {result['summary']}" + (f" -> {result['file']}" if result["status"] == "new" else ""), now)
    return result


def pull(kinds=("picks", "stats"), folder: Path | None = None, opener=None, now: float | None = None,
         check_stats: bool = True) -> list[dict]:
    folder = folder or inbox()
    results = [pull_one(k, folder, opener, now, check_stats) for k in kinds]
    text = report(results, folder)
    try:
        config.write_atomic(folder / LATEST, text + "\n")
    except OSError:
        pass
    return results


# ---- when to pull (the scheduled run) --------------------------------------------------
# Picks: at the week's first kickoff - the cards are in, so the sheet is final.
# Stats: 18 hours after the week's last game ends. The scoreboard gives
# kickoffs, not end times, so a game is taken to last GAME_LENGTH_S.
# Both come from the NFL scoreboard the app already keeps (results.load,
# refreshed by the nightly and game-day runs), so Thanksgiving, international
# games and a Saturday week 18 move the pulls with them. Until a week's
# scoreboard has been read, Thursday 8:15 pm / Monday 8:15 pm Eastern stand in.
# Once due, a file that isn't up yet (still last week's) is asked for again
# every RETRY_S until it is.
GAME_LENGTH_S = 3.5 * 3600
STATS_DELAY_S = 18 * 3600
RETRY_S = 30 * 60


def _season(now: float) -> int:
    from . import results
    return results.season_year(None, now=now)


def current_week(year: int, now: float) -> int:
    from . import results
    return max((w for w in range(1, 19) if results.week_starts(year, w) <= now), default=0)


def picks_time(year: int, week: int) -> float:
    from . import oddslock
    return oddslock.kickoff_time(year, week)


def last_game_end(year: int, week: int) -> float:
    import calendar
    from datetime import timedelta
    from . import oddslock, results
    kicks = [s.kickoff for s in results.load(year, week) if s.kickoff and not s.called_off]
    if kicks:
        return max(kicks) + GAME_LENGTH_S
    monday = results.wednesday(year, week) + timedelta(days=5)
    start = calendar.timegm((monday.year, monday.month, monday.day,
                             20 + oddslock._eastern_hours(monday), 15, 0, 0, 0, 0))
    return float(start) + GAME_LENGTH_S


def stats_time(year: int, week: int) -> float:
    return last_game_end(year, week) + STATS_DELAY_S


def plan(now: float, state: dict) -> dict:
    """{kind: (week wanted, when it was due, due now?)} for the scheduled run."""
    year = _season(now)
    week = current_week(year, now)
    out = {}
    if week:
        out["picks"] = (week, picks_time(year, week))
        for w in (week, week - 1):
            if w >= 1 and now >= stats_time(year, w):
                out["stats"] = (w, stats_time(year, w))
                break
        else:
            out["stats"] = (week, stats_time(year, week))
    result = {}
    for kind, (want, when) in out.items():
        mine = state.get(kind) or {}
        have = int(mine.get("week") or 0)
        last = float(mine.get("checked_at") or 0)
        go = now >= when and have < want and (last < when or now - last >= RETRY_S)
        result[kind] = (want, when, go)
    return result


def scheduled(folder: Path | None = None, opener=None, now: float | None = None,
              check_stats: bool = True) -> list[dict]:
    """Pull only what's due. Writes nothing when nothing is."""
    folder = folder or inbox()
    now = time.time() if now is None else now
    due = [k for k, (_, _, go) in plan(now, _load_state(folder)).items() if go]
    if not due:
        return []
    return pull(tuple(due), folder, opener, now, check_stats)


def _clock(ts: float) -> str:
    return time.strftime("%a %b %d %I:%M %p", time.localtime(ts))


def report(results: list[dict], folder: Path | None = None) -> str:
    folder = folder or inbox()
    lines = [f"ACQL site pull, {time.strftime('%a %b %d %I:%M %p')}  (files in {folder})"]
    for r in results:
        mark = {"new": "NEW", "unchanged": "same", "failed": "FAILED"}.get(r["status"], r["status"])
        lines.append(f"  {r['kind']:<6} {mark:<7} {r['summary']}" + (f"\n         saved as {r['file']}" if r["status"] == "new" else ""))
        if r.get("detail"):
            lines.append(r["detail"])
    if any(r["status"] == "new" for r in results):
        lines.append("  Nothing is live yet: the inbox isn't read by the dashboard or the website.")
    return "\n".join(lines)


def status(folder: Path | None = None) -> str:
    folder = folder or inbox()
    state = _load_state(folder)
    lines = [f"Pool inbox: {folder}"]
    for kind in FILES:
        s = state.get(kind) or {}
        checked = _clock(s["checked_at"]) if s.get("checked_at") else "never"
        lines.append(f"  {kind:<6} newest: {s.get('file') or '-'}   last checked: {checked}")
    now = time.time()
    try:
        steps = plan(now, state)
    except Exception as exc:  # noqa: BLE001 - the schedule is a nicety here
        return "\n".join(lines + [f"  (couldn't work out the schedule: {exc})"])
    words = {"picks": "first kickoff", "stats": "18h after the last game"}
    for kind, (week, when, go) in steps.items():
        have = int((state.get(kind) or {}).get("week") or 0)
        if have >= week:
            note = f"week {week} kept"
        elif now >= when:
            note = f"week {week} was due {_clock(when)} - " + ("pulling on the next run" if go else "not up yet, asking every 30 min")
        else:
            note = f"week {week} due {_clock(when)}"
        lines.append(f"  {kind:<6} ({words[kind]}): {note}")
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m acql.feeds.poolsite", description=__doc__.split("\n\n")[0])
    ap.add_argument("--only", choices=sorted(FILES))
    ap.add_argument("--status", action="store_true", help="show the inbox, no network")
    ap.add_argument("--no-check", action="store_true", help="don't run the import check on a new stats.xls")
    ap.add_argument("--scheduled", action="store_true",
                    help="pull only what's due: picks at first kickoff, stats 18h after the last game")
    args = ap.parse_args(argv)
    if args.status:
        print(status())
        return 0
    if args.scheduled:
        results = scheduled(check_stats=not args.no_check)
        print(report(results) if results else "Nothing due.")
        return 1 if any(r["status"] == "failed" for r in results) else 0
    results = pull((args.only,) if args.only else tuple(FILES), check_stats=not args.no_check)
    print(report(results))
    return 1 if any(r["status"] == "failed" for r in results) else 0


if __name__ == "__main__":
    sys.exit(main())
