"""The experiment history, read as data.

docs/operation-sunday-agents/EXPERIMENT_HISTORY.md is the one index of every
idea that has been tested. It is written for people, as tables; this reads
those tables back so the research can check itself against them:

    entries()     every row: its id, which section it is in ("closed", "running",
                  "proposed"), what it asked, and what came of it
    settled()     the "should not be raised again" list at the end
    known(id)     whether an id is already in the history

The hypothesis bench (bench.py) gives Claude the whole list before it
proposes anything, and refuses a proposal whose id is already there. A missing
or reshaped file gives an empty history, never an error - the bench then
works as it did before.

    python -m acql.training history     print it

No Qt here.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

FILE = Path(__file__).resolve().parents[2] / "docs" / "operation-sunday-agents" / "EXPERIMENT_HISTORY.md"
SECTIONS = {"closed": "closed", "running": "running", "proposed": "proposed"}


@dataclass(frozen=True)
class Entry:
    id: str
    section: str        # "closed", "running" or "proposed"
    question: str       # the hypothesis, rule or question
    outcome: str        # the verdict or the state it is in


def _plain(text: str) -> str:
    """A table cell without its markdown: no bold, no links, no strike-through."""
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    return re.sub(r"[*`~]", "", text).strip()


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def entries(path: Path | None = None) -> list[Entry]:
    try:
        lines = (path or FILE).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    out, section, header = [], None, None
    for line in lines:
        if line.startswith("## "):
            word = line[3:].split(":")[0].strip().casefold()
            section = next((v for k, v in SECTIONS.items() if word.startswith(k)), None)
            header = None
            continue
        if section is None or not line.startswith("|"):
            continue
        cells = _cells(line)
        if header is None:
            header = [c.casefold() for c in cells]
            continue
        if set(line.replace("|", "").strip()) <= set("-: "):
            continue                                        # the line under the header
        row = dict(zip(header, cells))
        ident = _plain(row.get("id", "")).split("[")[0].strip()
        if not ident:
            continue
        question = _plain(row.get("hypothesis") or row.get("rule") or row.get("question") or "")
        outcome = _plain(row.get("verdict") or row.get("state on 2026-11-14") or
                         next((row[k] for k in row if k.startswith("state")), "") or row.get("why it is worth one run") or "")
        out.append(Entry(ident, section, question, outcome))
    return out


def settled(path: Path | None = None) -> list[str]:
    """The settled leads, one line each."""
    try:
        text = (path or FILE).read_text(encoding="utf-8")
    except OSError:
        return []
    part = text.split("## Leads that are settled", 1)
    if len(part) < 2:
        return []
    return [_plain(line[2:]) for line in part[1].splitlines() if line.startswith("- ")]


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.casefold()).strip("-")


def known(ident: str, path: Path | None = None) -> bool:
    """Whether an id (or the same words spelled another way) is already in the history."""
    want = _slug(ident)
    return bool(want) and any(_slug(e.id) == want for e in entries(path))


def show(path: Path | None = None) -> str:
    found = entries(path)
    if not found:
        return f"No experiment history found at {path or FILE}."
    lines = []
    for section in ("running", "proposed", "closed"):
        rows = [e for e in found if e.section == section]
        if rows:
            lines.append(f"{section.upper()} ({len(rows)})")
            lines += [f"  {e.id}: {e.question}" + (f"  ->  {e.outcome}" if e.outcome else "") for e in rows]
            lines.append("")
    lines.append("SETTLED - not to be raised again")
    lines += [f"  - {s}" for s in settled(path)]
    return "\n".join(lines)
