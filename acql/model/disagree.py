"""Where Deadeye and the betting line took different sides.

Deadeye is the market's number nudged by a share of the computer models
(pricing.py). On most games the nudge changes the chance by a point or two
and the side not at all. The games where it does change the side are the
only ones where the models can win or lose the pool a pick - six through
week 9 of 2026, three right each way - so they are the place to look when
asking what the models are worth.

Both sides are priced here from the same stored numbers, the same way the
card is: the line alone through the pool's rule (analytics.predict_margin on
the market's margin), and Deadeye as priced (pricing.price_week). A locked
week keeps the numbers it had, so this is a replay of the model on the lines
it was held to - not the card as it was saved, which the Report card's
deadline view shows.

Nothing here changes a pick. No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .. import analytics
from ..models import Season, same_team
from . import predictions, pricing


@dataclass(frozen=True)
class Row:
    week: int
    index: int
    matchup: str
    line_side: str              # the side the line alone takes
    line_chance: float
    model_side: str             # the side Deadeye takes
    model_chance: float
    edge: float | None          # the models' own disagreement with the line, home side, points
    winner: str = ""            # the side credited ("" while the game is open)

    @property
    def decided(self) -> bool:
        return bool(self.winner)

    @property
    def model_right(self) -> bool | None:
        return same_team(self.model_side, self.winner) if self.decided else None

    @property
    def line_right(self) -> bool | None:
        return same_team(self.line_side, self.winner) if self.decided else None


@dataclass(frozen=True)
class Ledger:
    rows: list[Row] = field(default_factory=list)   # the games they differed on, newest week first
    compared: int = 0                               # decided games both could price
    weeks: tuple[int, ...] = ()

    @property
    def decided(self) -> list[Row]:
        return [r for r in self.rows if r.decided]

    @property
    def model_right(self) -> int:
        return sum(1 for r in self.decided if r.model_right)

    @property
    def line_right(self) -> int:
        return sum(1 for r in self.decided if r.line_right)

    def sentence(self) -> str:
        from ..version import MODEL_NAME
        if not self.compared:
            return "No finished game with stored lines to compare yet."
        differ = len(self.decided)
        text = (f"Of {self.compared} finished games, {MODEL_NAME} and the line alone took different sides in "
                f"{differ}")
        if differ:
            # a tie on an unlined game credits nobody, so the two need not add up to the games
            text += f": {MODEL_NAME} was right in {self.model_right}, the line in {self.line_right}"
        text += (". Everywhere else the models changed a chance and not a side, so these games are all "
                 "they have been worth to the card, either way.")
        open_ = len(self.rows) - differ
        if open_:
            text += f" {open_} more {'is' if open_ == 1 else 'are'} still to be played."
        return text


def ledger(season: Season) -> Ledger:
    """Every week with stored numbers, replayed both ways."""
    cached = getattr(season, "_disagree_ledger", None)
    if cached is not None:
        return cached
    rows: list[Row] = []
    compared = 0
    weeks = []
    for number, stored in sorted(predictions.stored_weeks().items()):
        week = season.weeks.get(number)
        if week is None or not stored:
            continue
        games = sorted(week.games, key=lambda g: g.index)
        try:
            ctx = pricing.context(season, number, games, stored)
            prices = pricing.price_week(season, number, games, ctx)
        except Exception:  # noqa: BLE001 - a week that can't be priced is left out
            continue
        used = False
        for price in prices:
            game = price.game
            if price.base is None or price.margin is None or price.typed:
                continue                # a typed spread is your number, not the market's
            alone = analytics.predict_margin(game, price.base)
            model = price.prediction()
            if alone is None or model is None:
                continue
            used = True
            compared += game.played
            if same_team(alone.pick, model.pick):
                continue
            shown = predictions.display_team
            rows.append(Row(week=number, index=game.index, matchup=game.label, line_side=shown(alone.pick),
                            line_chance=alone.chance, model_side=shown(model.pick), model_chance=model.chance,
                            edge=price.edge, winner=shown(game.winner) if game.played else ""))
        if used:
            weeks.append(number)
    rows.sort(key=lambda r: (-r.week, r.index))
    out = Ledger(rows, compared, tuple(weeks))
    try:
        season._disagree_ledger = out
    except Exception:  # noqa: BLE001 - a season that takes no attributes: worked out again
        pass
    return out
