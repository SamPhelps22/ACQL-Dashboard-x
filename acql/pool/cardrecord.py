"""What each card would have won: yours, the likeliest card and the long shot.

The planner (weekplan.py) says a card built to finish first wins the week
more often than the card that takes every likelier side, at the price of a
game or so a week. That rests on simulated weeks. This is the other half:
each finished week scored three ways, with the pool's own payout rule, to see
what each card would actually have taken.

Only the picks differ. Each card is given the Big Loser points you really
scored that week, and is played against the totals the other coaches really
had, so the difference between two rows is the game picks alone:

    a card's total  =  your official total  -  your regular wins  +  the card's

"Your card" is therefore your official week, to the point, and its place
and payout are the pool's own (analytics.week_payouts does the sums for all
three - there is no second copy of the rule here).

A card kept before the week's deadline is the record. One saved after it,
or rebuilt later from the stored lines, is shown and said so: its lines
were not the ones a card could have used.

No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from types import SimpleNamespace

from .. import analytics
from ..models import Season
from ..version import MODEL_NAME
from . import cards

YOURS, LIKELIEST, LONG_SHOT = "yours", "likeliest", "longshot"
NAMES = {YOURS: "Your card", LIKELIEST: f"{MODEL_NAME}'s card", LONG_SHOT: "Long shot card"}
#: The same, mid-sentence.
IN_WORDS = {YOURS: "your card", LIKELIEST: f"{MODEL_NAME}'s card", LONG_SHOT: "the long shot card"}
RECORD, LATE, REBUILT = "record", "saved late", "rebuilt"
#: Fewer record weeks than this and the totals say so rather than point anywhere.
ENOUGH_WEEKS = 8


@dataclass(frozen=True)
class CardScore:
    regular: int            # game picks credited
    total: int              # with your Big Loser points that week
    place: int              # 1 = the week's best total
    tied: int               # other coaches level with it
    paid: float             # its share of the pot (0 unless it had the best total)
    owed: float             # what it paid in: a point a game behind the best

    @property
    def net(self) -> float:
        return round(self.paid - self.owed, 2)

    @property
    def first(self) -> bool:
        return self.place == 1


@dataclass(frozen=True)
class WeekRow:
    week: int
    games: int
    entrants: int           # coaches scored that week, you among them
    best_other: int         # the best total among the other coaches
    status: str             # RECORD, LATE or REBUILT - how Deadeye's card for the week was kept
    cards: dict[str, CardScore] = field(default_factory=dict)


@dataclass(frozen=True)
class Totals:
    weeks: int = 0
    regular: int = 0
    firsts: int = 0         # weeks with the best total, shared or not
    net: float = 0.0


@dataclass(frozen=True)
class Record:
    rows: list[WeekRow] = field(default_factory=list)

    def totals(self, card: str, *, record_only: bool = False) -> Totals:
        """A card's season, over the weeks every card has a score for."""
        used = [r for r in self.rows if card in r.cards and (r.status == RECORD or not record_only)]
        return Totals(len(used), sum(r.cards[card].regular for r in used),
                      sum(r.cards[card].first for r in used), round(sum(r.cards[card].net for r in used), 2))

    @property
    def record_weeks(self) -> int:
        return sum(1 for r in self.rows if r.status == RECORD)

    def sentence(self) -> str:
        """The record weeks in a line - and how much to read into them."""
        n = self.record_weeks
        if not n:
            return (f"No finished week yet has a card of {MODEL_NAME}'s that was kept before its deadline; "
                    "the rows below were saved late or rebuilt, so they are not a record.")
        parts = []
        for card in (YOURS, LIKELIEST, LONG_SHOT):
            t = self.totals(card, record_only=True)
            if t.weeks:
                parts.append(f"{IN_WORDS[card]} {t.regular} right, first {t.firsts} time"
                             f"{'' if t.firsts == 1 else 's'}, {t.net:+.0f} points")
        text = f"Over the {n} week{'' if n == 1 else 's'} with a card kept before the deadline: " + "; ".join(parts) + "."
        if n < ENOUGH_WEEKS:
            text += (f" {n} week{'' if n == 1 else 's'} is too few to tell the cards apart: one week's pot is "
                     "bigger than the gaps between them.")
        return text


def status_of(snap: cards.Snapshot, lock: float | None) -> str:
    if snap.rebuilt:
        return REBUILT
    return RECORD if (lock is not None and snap.at and snap.at <= lock) else LATE


def _scores(season: Season, number: int, coach_key: str) -> dict[str, int]:
    """The week's totals, coach by coach: the official export's where it covers
    the week and you, the pick sheets' otherwise."""
    official = analytics.official_scores(season, number)
    if coach_key in official:
        return {k: int(v) for k, v in official.items()}
    week = season.weeks[number]
    return {k: int(line.total_wins) for k, line in week.lines.items() if line.total_wins is not None}


def _score(scores: dict[str, int], coach_key: str, total: int, regular: int) -> CardScore:
    played = dict(scores)
    played[coach_key] = int(total)
    stand_in = SimpleNamespace(lines={k: SimpleNamespace(total_wins=v) for k, v in played.items()})
    paid = analytics.week_payouts(stand_in).get(coach_key, 0.0)
    owed = analytics.week_owed(stand_in).get(coach_key, 0.0)
    others = [v for k, v in played.items() if k != coach_key]
    return CardScore(regular=int(regular), total=int(total), place=1 + sum(1 for v in others if v > total),
                     tied=sum(1 for v in others if v == total), paid=float(paid), owed=float(owed))


def week_row(season: Season, number: int, coach_key: str, snap: cards.Snapshot | None = None,
             lock: float | None = None) -> WeekRow | None:
    """One finished week, three ways - None when it isn't scored, you have no
    line on it, or there is no card of the model's to set beside yours."""
    week = season.weeks.get(number)
    mine = week.lines.get(coach_key) if week is not None else None
    if week is None or not week.scored or mine is None or mine.total_wins is None:
        return None
    snap = snap if snap is not None else cards.model(number)
    if snap is None:
        return None
    snap = cards.aligned(snap, cards._slate(week.games))
    scores = _scores(season, number, coach_key)
    if coach_key not in scores:
        return None
    my_total, my_regular = scores[coach_key], int(mine.regular_wins or 0)
    out = {YOURS: _score(scores, coach_key, my_total, my_regular)}
    for card, take in ((LIKELIEST, snap.plain or snap.take), (LONG_SHOT, snap.planned)):
        if not take:
            continue
        hits, graded = cards._hits(take, week)
        if graded:
            out[card] = _score(scores, coach_key, my_total - my_regular + hits, hits)
    if len(out) == 1:
        return None
    others = [v for k, v in scores.items() if k != coach_key]
    return WeekRow(week=number, games=sum(1 for g in week.games if g.played), entrants=len(scores),
                   best_other=max(others, default=0), status=status_of(snap, lock), cards=out)


def record(season: Season, coach_key: str | None) -> Record:
    """Every finished week the pool's totals cover, oldest first."""
    if not coach_key:
        return Record()
    from ..feeds import oddslock, results
    year = results.season_year(season)
    final = set(season.final_weeks()) if hasattr(season, "final_weeks") else None
    rows = []
    for number in sorted(season.weeks):
        if final is not None and number not in final:
            continue                    # still in progress: the totals aren't the week's yet
        try:
            lock = oddslock.lock_time(year, number)
        except Exception:  # noqa: BLE001 - without a lock time the card can't be called the record
            lock = None
        found = week_row(season, number, coach_key, lock=lock)
        if found is not None:
            rows.append(found)
    return Record(rows)
