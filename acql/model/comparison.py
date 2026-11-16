"""Is the model working? Deadeye against the betting line, every way it is measured, in one place.

The answer lives in four files the research ground writes, each from a
different angle, and until now on three pages:

    data/training/record/latest.json        Deadeye's cards saved before each deadline, scored
    data/training/latest/verdict.json       the weekly training run: walk-forward over the archive,
                                            and this season at the deadline
    data/training/prereg/latest.json        the tests written down before their games
    data/training/overnight/<day>/status.json   the locked research forecasts, judged

This reads them - it imports nothing from the training package, which the
dashboard must not - and lays them out as rows on the two questions kept
apart everywhere:

    probability   did the home side win (Deadeye's straight-up chances)
    ACQL          was the side credited under the pool's line (the picks)

Every figure is Deadeye's lead over the line alone, in log loss a game:
positive favours Deadeye. The two questions are never added together.

Nothing here changes a pick. No Qt here.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

from ..store import data_dir

PROBABILITY, ACQL = "probability", "acql"
#: The Model Lab's bar: this many games before a lead is a case.
GAMES_NEEDED = 150
HEADERS = ["Evidence", "Games", "Deadeye's lead", "Could be from", "Picks right", "Reading"]


@dataclass(frozen=True)
class Row:
    evidence: str
    kind: str                   # "record", "archive", "replay", "test", "locked"
    games: int
    edge: float | None = None   # Deadeye's lead over the line alone; positive favours Deadeye
    low: float | None = None
    high: float | None = None
    picks: str = ""
    note: str = ""

    @property
    def reading(self) -> str:
        if self.note:
            return self.note
        if self.edge is None:
            return "no score yet"
        if self.low is None or self.high is None:
            return "too few weeks for a range"
        if self.low > 0:
            return "Deadeye ahead" + ("" if self.games >= GAMES_NEEDED else f" - but under {GAMES_NEEDED} games")
        if self.high < 0:
            return "the line ahead" + ("" if self.games >= GAMES_NEEDED else f" - but under {GAMES_NEEDED} games")
        return "cannot be told apart"

    def cells(self) -> list:
        return [self.evidence, self.games, "-" if self.edge is None else f"{self.edge:+.4f}",
                "-" if self.low is None else f"{self.low:+.4f} to {self.high:+.4f}", self.picks or "-", self.reading]


@dataclass
class Comparison:
    rows: dict[str, list[Row]] = field(default_factory=lambda: {PROBABILITY: [], ACQL: []})
    sources: dict[str, float] = field(default_factory=dict)    # file -> when it was written

    @property
    def empty(self) -> bool:
        return not any(self.rows.values())

    def headline(self) -> str:
        """One honest sentence from the record, the evidence that counts most."""
        rec = next((r for r in self.rows[ACQL] if r.kind == "record"), None)
        if rec is None or rec.edge is None:
            return ("No card of Deadeye's saved before a deadline has been scored yet, so the record can't "
                    "answer the question.")
        leader = "Deadeye" if rec.edge > 0 else "the line alone"
        return (f"On the cards Deadeye saved before each deadline - the only record that is not a replay - "
                f"{leader} has been the better of the two over {rec.games} games ({rec.edge:+.4f} a game), "
                f"and they {'cannot be told apart' if rec.reading == 'cannot be told apart' else 'differ: ' + rec.reading}. "
                f"The Model Lab's bar for calling either better is {GAMES_NEEDED} games.")


def _load(*parts) -> dict | None:
    try:
        found = json.loads(data_dir().joinpath(*parts).read_text(encoding="utf-8"))
        return found if isinstance(found, dict) else None
    except (OSError, ValueError):
        return None


def _num(value) -> float | None:
    return float(value) if isinstance(value, (int, float)) else None


def _record(found: dict, out: Comparison) -> None:
    tracks = (found.get("tracks") or {}).get("record") or {}
    for track in (PROBABILITY, ACQL):
        s = tracks.get(track) or {}
        if s.get("games", 0) < 2:
            continue
        e = s.get("deadeye_vs_market") or {}
        out.rows[track].append(Row(
            "Cards saved before the deadline", "record", int(s["games"]), _num(e.get("edge")), _num(e.get("low")),
            _num(e.get("high")),
            picks=f"{(s.get('deadeye') or {}).get('right')} v {(s.get('market') or {}).get('right')}"))


def _verdict(found: dict, out: Comparison) -> None:
    # The training run scores the credited side: the ACQL question. Its rows are the line's
    # lead over Deadeye; turned round here so every row reads the same way.
    def flip(x: dict) -> tuple:
        edge, low, high = _num(x.get("edge")), _num(x.get("low")), _num(x.get("high"))
        return (None if edge is None else -edge, None if high is None else -high, None if low is None else -low)
    line = ((found.get("archive") or {}).get("challengers") or {}).get("Betting line only") or {}
    for part, label in (("all", "Archive, walked forward"), ("held_back", "Archive, seasons held back")):
        x = line.get(part) or {}
        if x.get("games"):
            edge, low, high = flip(x)
            out.rows[ACQL].append(Row(f"{label} ({x['games']:,} games)", "archive", int(x["games"]), edge, low, high,
                                      picks=f"{x.get('in_use_right')} v {x.get('right')}"))
    now = ((found.get("this_season") or {}).get("challengers") or {}).get("Betting line only") or {}
    if now.get("games"):
        edge, low, high = flip(now)
        out.rows[ACQL].append(Row("This season at the deadline, replayed", "replay", int(now["games"]), edge, low,
                                  high, picks=f"{now.get('in_use_right')} v {now.get('right')}"))


def _tests(found: dict, out: Comparison) -> None:
    plan = next((p for p in found.get("plans") or [] if str(p.get("id", "")).startswith("market-only")), None)
    if plan is None:
        return
    # the plan's score is its lead over Deadeye: turned round, as above
    edge, low, high = _num(plan.get("edge")), _num(plan.get("low")), _num(plan.get("high"))
    out.rows[ACQL].append(Row(
        f"Pre-registered test {plan['id']} (from week 11)", "test", int(plan.get("games") or 0),
        None if not plan.get("games") else -edge, None if high is None else -high, None if low is None else -low,
        note="" if plan.get("games", 0) >= GAMES_NEEDED else str(plan.get("call") or "")))


def _locked(out: Comparison) -> None:
    folder = data_dir() / "training" / "overnight"
    try:
        days = sorted(p.name for p in folder.iterdir() if p.is_dir())
    except OSError:
        return
    for day in reversed(days):
        found = _load("training", "overnight", day, "status.json")
        tracks = (((found or {}).get("stages") or {}).get("locks") or {}).get("tracks")
        if tracks:
            out.sources[f"overnight/{day}"] = float((found or {}).get("finished") or 0)
            for track in (PROBABILITY, ACQL):
                t = tracks.get(track) or {}
                if t:
                    games, weeks = int(t.get("games") or 0), int(t.get("weeks") or 0)
                    note = (f"nominated - a case for you" if t.get("nominee") else
                            f"{weeks} week{'' if weeks == 1 else 's'} of the 10 needed")
                    out.rows[track].append(Row("Research forecasts locked before the deadline", "locked", games,
                                               note=note))
            return


def build() -> Comparison:
    """Every source that is on disk; a missing or damaged one is left out, never an error."""
    out = Comparison()
    for parts, read in ((("training", "record", "latest.json"), _record),
                        (("training", "latest", "verdict.json"), _verdict),
                        (("training", "prereg", "latest.json"), _tests)):
        found = _load(*parts)
        if found is None:
            continue
        try:
            read(found, out)
            out.sources["/".join(parts[1:])] = float(found.get("made") or 0)
        except (KeyError, TypeError, ValueError, AttributeError):
            continue
    try:
        _locked(out)
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    return out
