"""The lined games: the pool's one structural edge, on one board.

A favourite of 6.5 points or more carries a pool line and has to win by at
least it. The commissioner posts the next whole number above the spread, so
the favourite needs to beat the market by half a point to a point - and over
1999-2025 a favourite under that habit was credited 47-48% of the time
(docs/audit-2026-11-14/ACQL_OPTIMIZATION_REPORT.md). The pool, meanwhile,
puts about 70% of its picks on those favourites. So a lined game is where a
pick is both slightly better than even and against most of the field.

Two things here, neither of which changes a pick:

    board(season, week)   this week's lined games: the pool's line against
                          the market now, the chance the favourite is
                          credited, the side Deadeye takes, and how much of
                          the pool is on the favourite. Before the sheet is
                          in, the line the commissioner would post by habit
                          stands in, and is marked as expected.
    count(season)         the season so far on the pool's REAL lines: how
                          often the favourite was credited, and how the
                          app's rule - the side the market number says
                          clears the pool's bar - has done. A standing count,
                          to be read at 100 games and not before.

The side Deadeye takes comes from pricing.py and analytics.predict_margin,
as everywhere; nothing is worked out a second way.

No Qt here.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

from .. import analytics
from ..models import Game, Season, same_team

#: The standing count is not worth reading before this many real lined games.
ENOUGH_GAMES = 100


@dataclass(frozen=True)
class Row:
    index: int
    matchup: str
    favourite: str
    underdog: str
    line: float                 # the pool's line
    need: int                   # points the favourite must win by
    expected: bool              # the line is the commissioner's habit, not yet his sheet
    market: float | None        # the favourite's margin by the market now
    cover: float | None         # the market's chance the favourite is credited
    pick: str = ""              # the side Deadeye takes
    chance: float | None = None  # ...and its chance of being credited
    crowd: float | None = None  # share of the pool on the favourite
    crowd_known: bool = False   # counted off the pick sheet, not expected
    played: bool = False

    @property
    def gap(self) -> float | None:
        """The market's margin less the pool's line: negative when the pool asks for more."""
        return None if self.market is None else round(self.market - self.line, 1)

    @property
    def on_favourite(self) -> bool:
        return bool(self.pick) and same_team(self.pick, self.favourite)


def _lined(game: Game, base: float | None, posted: bool) -> tuple[Game, bool] | None:
    """The game with a pool line on it: its own, or - before the sheet is in -
    the one the commissioner's habit would give it. None for a straight game;
    once his lines are `posted`, a game he left straight is straight."""
    if game.line is not None:
        return game, False
    if base is None or posted:
        return None
    from ..model import backtest
    line = backtest.pool_line(base)
    if line is None:
        return None
    return replace(game, line=line, line_favourite=game.home if base > 0 else game.away), True


def board(season: Season, week: int) -> list[Row]:
    """This week's lined games, the biggest gap against the favourite first."""
    from ..model import pricing
    from ..model.predictions import display_team
    from . import picks
    found = season.weeks.get(week)
    if found is None:
        return []
    games = sorted(found.games, key=lambda g: g.index)
    prices = {p.game.index: p for p in pricing.price_week(season, week, games)}
    try:
        sheet = picks.load(week)
    except Exception:  # noqa: BLE001 - no sheet is the usual state before the deadline
        sheet = None
    posted = sheet is not None or any(g.line is not None for g in games)
    rows = []
    for game in games:
        price = prices.get(game.index)
        base = price.base if price is not None else None
        made = _lined(game, base, posted)
        if made is None:
            continue
        lined, expected = made
        favourite = lined.line_favourite
        home_fav = same_team(favourite, lined.home)
        market = None if base is None else (base if home_fav else -base)
        need = analytics.line_need(lined.line)
        guess = None
        if price is not None and price.margin is not None:
            guess = analytics.predict_margin(lined, price.margin, sd=price.sd, source=price.source)
        crowd, known = None, False
        if price is not None:
            try:
                crowd = pricing.crowd_share(season, week, lined, favourite, price.spread, sheet)
                row = sheet.game_for(lined.away, lined.home) if sheet is not None else None
                known = row is not None and row.share_on(favourite) is not None
            except Exception:  # noqa: BLE001 - the board without the crowd's column
                crowd = None
        rows.append(Row(
            index=game.index, matchup=game.label, favourite=display_team(favourite),
            underdog=display_team(lined.line_underdog),
            line=float(lined.line), need=need, expected=expected, market=market,
            cover=None if market is None else analytics.cover_chance(market, need),
            pick=display_team(guess.pick) if guess is not None else "",
            chance=guess.chance if guess is not None else None,
            crowd=crowd, crowd_known=known, played=game.played))
    rows.sort(key=lambda r: (r.played, r.gap if r.gap is not None else 0.0))
    return rows


@dataclass(frozen=True)
class Count:
    """The season on the pool's real lines."""

    games: int = 0              # decided lined games with a market number
    favourite: int = 0          # the favourite was credited
    rule: int = 0               # the app's rule took the credited side
    crowd_games: int = 0        # of them, games with a pick sheet
    crowd_on_favourite: float = 0.0   # the pool's average share on the favourite there
    crowd_right: int = 0        # the pool's majority side was credited
    first_week: int = 0
    last_week: int = 0

    @property
    def underdog(self) -> int:
        return self.games - self.favourite

    @property
    def enough(self) -> bool:
        return self.games >= ENOUGH_GAMES

    def sentence(self) -> str:
        if not self.games:
            return "No lined game has been decided yet this season."
        text = (f"This season, weeks {self.first_week}-{self.last_week}: {self.games} lined games on the pool's own "
                f"lines. The favourite was credited in {self.favourite}; the side the market number pointed to was "
                f"right in {self.rule}; the underdog every time would have been right in {self.underdog}.")
        if self.crowd_games:
            text += (f" The pool put {self.crowd_on_favourite:.0%} of its picks on the favourite, and its majority "
                     f"side was right in {self.crowd_right} of {self.crowd_games}.")
        if not self.enough:
            text += f" {self.games} games settle nothing: this is a count to read at {ENOUGH_GAMES}, not a result."
        return text


def count(season: Season, first_week: int = 1) -> Count:
    """Every decided lined game from `first_week` on, by the line the pool really posted."""
    from ..model import pricing
    from . import picks
    games = favourite = rule = crowd_games = crowd_right = 0
    share = 0.0
    weeks = []
    for number in sorted(season.weeks):
        if number < first_week:
            continue
        slate = sorted(season.weeks[number].games, key=lambda g: g.index)
        decided = [g for g in slate if g.line is not None and g.played]
        if not decided:
            continue
        try:
            prices = {p.game.index: p for p in pricing.price_week(season, number, slate)}
        except Exception:  # noqa: BLE001 - a week that can't be priced is left out of the count
            continue
        try:
            sheet = picks.load(number)
        except Exception:  # noqa: BLE001
            sheet = None
        for game in decided:
            price = prices.get(game.index)
            if price is None or price.base is None:
                continue
            home_fav = same_team(game.line_favourite, game.home)
            market = price.base if home_fav else -price.base
            credited = same_team(game.winner, game.line_favourite)
            took_fav = analytics.cover_chance(market, analytics.line_need(game.line)) > 0.5
            games += 1
            favourite += credited
            rule += took_fav == credited
            weeks.append(number)
            row = sheet.game_for(game.away, game.home) if sheet is not None else None
            on_fav = row.share_on(game.line_favourite) if row is not None else None
            if on_fav is not None:
                crowd_games += 1
                share += on_fav
                crowd_right += (on_fav > 0.5) == credited and on_fav != 0.5
    return Count(games=games, favourite=favourite, rule=rule, crowd_games=crowd_games,
                 crowd_on_favourite=share / crowd_games if crowd_games else 0.0, crowd_right=crowd_right,
                 first_week=min(weeks, default=0), last_week=max(weeks, default=0))
