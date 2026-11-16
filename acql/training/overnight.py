"""The overnight run: everything the research ground keeps score of, in one pass, and one page to read.

    python -m acql.training overnight            run what is due, write the morning summary
    python -m acql.training overnight --email    ...and email the summary to the card's own address
    python -m acql.training overnight --again    run every stage again, even ones done today

The stages, in order. Each is recorded as it finishes, so a run that is killed
(the PC sleeping, say) picks up where it stopped when started again the same
day, and a stage that fails is written down and the rest still run:

    training run     the weekly walk-forward run, when the newest is 6+ days old
                     (it takes about 23 minutes; it holds its own lock, so it is
                     never started beside one already going)
    saved record     Deadeye's cards saved before each deadline, scored against
                     the line (record.py)
    tests            the pre-registered tests, with each one's pace (prereg.py)
    locks            the weekly locked forecasts checked against their chain, and
                     the scored ones judged (lablocks.py) - read only: the
                     champions file is updated by `lab score`, not here

Nothing here goes online, and nothing changes a pick, a card, a lock or the
dashboard. It runs at below-normal priority, so a PC in use doesn't notice it.
Everything is written under data/training/overnight/<date>/.

No Qt here.
"""

from __future__ import annotations

import json
import os
import time
import traceback
from pathlib import Path

from . import data

STAGES = ("training run", "saved record", "tests", "locks")
LOCK = "overnight.lock"
#: The training run is redone when the newest is this old (the weekly job's own rule).
RUN_EVERY_S = 6 * 86400


def folder(day: str | None = None) -> Path:
    where = data.folder() / "overnight" / (day or time.strftime("%Y-%m-%d"))
    where.mkdir(parents=True, exist_ok=True)
    return where


def _read(path: Path) -> dict:
    try:
        found = json.loads(path.read_text(encoding="utf-8"))
        return found if isinstance(found, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(path: Path, body: dict) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(body, indent=1, default=str), encoding="utf-8")
    os.replace(tmp, path)


def _quietly() -> None:
    """Below-normal priority on Windows, a little nice elsewhere. Never fails the run."""
    try:
        if os.name == "nt":
            import ctypes
            kernel = ctypes.windll.kernel32
            kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)   # BELOW_NORMAL_PRIORITY_CLASS
        else:
            os.nice(5)
    except Exception:  # noqa: BLE001
        pass


# ---- the stages ------------------------------------------------------------------------------------
def _training(now: float) -> dict:
    from . import verdict
    from .__main__ import run_once
    newest = verdict.latest()
    age = now - float(newest.get("made", 0)) if newest else None
    if age is not None and age < RUN_EVERY_S:
        return {"skipped": f"the newest run is {age / 86400:.1f} days old"}
    import argparse
    args = argparse.Namespace(no_trees=False, no_check=False, no_books=False, quiet=True)
    code = run_once(args)
    if code is None:
        return {"skipped": "another training run is still going"}
    if code != 0:
        raise RuntimeError(f"the training run finished with code {code} (a leak check did not pass)")
    return {"ran": True}


def _saved_record(year: int) -> dict:
    from . import record
    found = record.run(year)
    out = {}
    for pile, tracks in (found.get("tracks") or {}).items():
        for track, s in tracks.items():
            if s.get("games", 0) < 2:
                continue
            e = s.get("deadeye_vs_market") or {}
            out[f"{pile} / {track}"] = {
                "games": s["games"], "weeks": s.get("weeks"), "edge": e.get("edge"), "low": e.get("low"),
                "high": e.get("high"), "deadeye_right": s["deadeye"].get("right"),
                "market_right": s["market"].get("right")}
    return {"piles": out}


def _tests() -> dict:
    from . import prereg
    return {"plans": [{k: p.get(k) for k in ("id", "fingerprint", "games", "edge", "low", "high", "call", "weeks_to_go")}
                      for p in prereg.run()]}


def _locks() -> dict:
    from . import lablocks
    problems = lablocks.verify()
    files = [p.name for p in lablocks.week_files()]
    judged = lablocks.judge(write=False) or {}
    tracks = {t: {"games": j["games"], "weeks": j["weeks"], "nominee": j["nominee"], "why": j["why"]}
              for t, j in judged.items()}
    return {"problems": problems, "files": files, "tracks": tracks}


def run(*, again: bool = False, now: float | None = None, year: int | None = None, stages=None) -> dict:
    """Every stage that is due, recorded one at a time; then the summary. Returns the status."""
    from ..runlock import RunLock
    now = time.time() if now is None else now
    if year is None:
        from ..feeds import results
        year = results.season_year()
    where = folder(time.strftime("%Y-%m-%d", time.localtime(now)))
    status_path = where / "status.json"
    with RunLock(data.folder() / LOCK) as mine:
        if not mine:
            return {"refused": "another overnight run is still going"}
        _quietly()
        status = {} if again else _read(status_path)
        status.setdefault("stages", {})
        status["started"] = status.get("started") or now
        work = stages or {"training run": lambda: _training(now), "saved record": lambda: _saved_record(year),
                          "tests": _tests, "locks": _locks}
        for name in STAGES:
            kept = status["stages"].get(name) or {}
            if kept.get("ok") and not again:
                continue                                    # done earlier today: picked up where it stopped
            began = time.time()
            try:
                found = work[name]()
                status["stages"][name] = {"ok": True, "at": time.time(), "took": round(time.time() - began, 1),
                                          **found}
            except Exception as exc:  # noqa: BLE001 - written down; the other stages still run
                status["stages"][name] = {"ok": False, "at": time.time(), "took": round(time.time() - began, 1),
                                          "error": f"{type(exc).__name__}: {exc}",
                                          "trace": traceback.format_exc()[-2000:]}
            _write(status_path, status)
        status["finished"] = time.time()
        _write(status_path, status)
        text = summary(status, previous(where))
        (where / "summary.md").write_text(text, encoding="utf-8")
        latest = data.folder() / "overnight" / "latest.md"
        latest.write_text(text, encoding="utf-8")
        return status


def previous(where: Path) -> dict | None:
    """The status of the last overnight run before this one, for "since last time"."""
    days = sorted(p for p in where.parent.iterdir() if p.is_dir() and p.name < where.name)
    for day in reversed(days):
        found = _read(day / "status.json")
        if found.get("finished"):
            return found
    return None


# ---- the page to read ---------------------------------------------------------------------------
def _signed(value) -> str:
    return "-" if value is None else f"{value:+.4f}"


def summary(status: dict, before: dict | None = None) -> str:
    st = status.get("stages") or {}
    when = time.strftime("%a %b %d, %I:%M %p", time.localtime(status.get("finished") or time.time()))
    lines = [f"# Operation Sunday overnight run - {when}", ""]
    failed = [n for n in STAGES if n in st and not st[n].get("ok")]
    lines.append("Every stage ran." if not failed else f"**{len(failed)} stage(s) failed:** {', '.join(failed)}. "
                 "The rest ran; details below.")
    lines.append("")

    rec = (st.get("saved record") or {}).get("piles") or {}
    old = ((before or {}).get("stages", {}).get("saved record") or {}).get("piles") or {}
    lines.append("## Deadeye against the line - cards saved before each deadline")
    for key in ("record / acql", "record / probability"):
        r = rec.get(key)
        if not r:
            continue
        new = r["games"] - (old.get(key) or {}).get("games", r["games"]) if old else None
        rng = "no range yet" if r["low"] is None else f"{_signed(r['low'])} to {_signed(r['high'])}"
        lines.append(f"- {key.split(' / ')[1]}: {r['games']} games over {r['weeks']} weeks"
                     + (f" ({new:+d} since the last report)" if new else "")
                     + f". Deadeye's lead {_signed(r['edge'])} ({rng}); picks right {r['deadeye_right']} "
                       f"against the line's {r['market_right']}.")
    if not rec:
        lines.append("- Not scored this time (see the failures below).")
    lines.append("- Positive favours Deadeye. Read nothing into it below 150 games.")
    lines.append("")

    lines.append("## Pre-registered tests (judged only on games after each was written)")
    for p in (st.get("tests") or {}).get("plans") or []:
        lines.append(f"- {p['id']} [{p['fingerprint']}]: {p['games']} games, lead {_signed(p['edge'])} - {p['call']}")
    lines.append("")

    locks = st.get("locks") or {}
    lines.append("## Locked research forecasts")
    if locks.get("problems"):
        lines.append("- **The lock chain has problems:** " + "; ".join(locks["problems"]))
    elif "files" in locks:
        lines.append(f"- {len(locks['files'])} week(s) locked, chain intact: {', '.join(locks['files']) or 'none'}.")
    for track, t in (locks.get("tracks") or {}).items():
        lines.append(f"- {track} track: {t['why']}" + (f" **Nominee: {t['nominee']}** - a case for you, never a switch."
                                                       if t.get("nominee") else ""))
    lines.append("")

    tr = st.get("training run") or {}
    lines.append("## Training run")
    lines.append("- " + ("ran this time; the Model Lab shows its verdict." if tr.get("ran") else
                         tr.get("skipped") or tr.get("error") or "not run"))
    lines.append("")

    if failed:
        lines.append("## What failed")
        for n in failed:
            lines.append(f"- {n}: {st[n].get('error')}")
        lines.append("")
    lines.append("Nothing here changed a pick, a card or a lock. Written by `python -m acql.training overnight`.")
    return "\n".join(lines) + "\n"


def email(text: str, *, dry_run: bool = False) -> list[str]:
    """The summary to the card's own addresses (never the pool's list)."""
    from ..site import cardmail
    head = text.splitlines()[0].lstrip("# ").strip()
    return cardmail.send_note(head, text, dry_run=dry_run, event="overnight")
