"""Leverage: what each of this week's picks does for your season (pool/leverage.py works it out)."""

from __future__ import annotations

from PySide6.QtWidgets import QLabel, QVBoxLayout

from ...places import LEVERAGE as title_
from ...pool import leverage
from ...version import MODEL_NAME
from ..widgets import Card, StatTile, TableModel, make_table, section, tile_grid
from .base import Page

GAME_HEADERS = ["Game", f"{MODEL_NAME} takes", "Chance", "Pool on it", "Other side: title", "Other side: top 3",
                "Leader", "Chase card"]
(COL_GAME, COL_PICK, COL_CHANCE, COL_POOL, COL_TITLE, COL_TOP3, COL_LEADER, COL_CHASE) = range(8)
RIVAL_HEADERS = ["Coach", "Wins", "Gap", "Title odds", "Games on the other side"]
LINED_HEADERS = ["Game", "Pool line", "Market", "Gap", "Favourite credited", f"{MODEL_NAME} takes", "Chance",
                 "Pool on the favourite"]
#: A flip that moves the odds less than this (in points of 0..1) reads as "no difference".
NOTICE = 0.0005


def _pts(value: float) -> str:
    """Points of odds, signed: "+0.4 pts", "−1.2 pts"."""
    pts = value * 100
    if abs(pts) < NOTICE * 100:
        return "0.0 pts"
    sign = "+" if pts > 0 else "−"
    return f"{sign}{abs(pts):.1f} pts"


def _odds(value: float) -> str:
    return "<0.1%" if 0 < value < 0.001 else f"{value:.1%}"


class LeveragePage(Page):
    title = title_
    subtitle = ("What each pick this week does for your chance of winning the season - "
                "where the coaches above you are likely to be, and you're not")
    icon = "\N{SCALES}"

    def build(self) -> None:
        self.layout_.addWidget(section(self.title, self.subtitle))
        self.tile_title = StatTile("Title Odds")
        self.tile_top3 = StatTile("Top-3 Odds")
        self.tile_chase = StatTile("Chase Card")
        self.tile_lever = StatTile("Biggest Lever")
        self._tiles = (self.tile_title, self.tile_top3, self.tile_chase, self.tile_lever)
        self.layout_.addLayout(tile_grid(list(self._tiles), per_row=4))

        self.games_card = Card("Every game, by what it does for your season")
        self.games_box = QVBoxLayout()
        self.games_card.body().addLayout(self.games_box)
        self.games_note = self._note()
        self.games_card.add(self.games_note)
        self.layout_.addWidget(self.games_card)

        self.rivals_card = Card("Who to watch")
        self.rivals_box = QVBoxLayout()
        self.rivals_card.body().addLayout(self.rivals_box)
        self.rivals_note = self._note()
        self.rivals_card.add(self.rivals_note)
        self.layout_.addWidget(self.rivals_card)

        self.lined_card = Card("Lined games - the favourite has to clear the pool's line")
        self.lined_box = QVBoxLayout()
        self.lined_card.body().addLayout(self.lined_box)
        self.lined_note = self._note()
        self.lined_card.add(self.lined_note)
        self.layout_.addWidget(self.lined_card)

    @staticmethod
    def _note() -> QLabel:
        label = QLabel("")
        label.setObjectName("Muted")
        label.setWordWrap(True)
        return label

    def restyle(self) -> None:
        self.refresh_now()

    def refresh(self) -> None:
        season = self.season
        assert season is not None  # guaranteed by Page.refresh_now()
        self._lined_for(season)
        found = leverage.report(season)
        self.clear_layout(self.games_box)
        self.clear_layout(self.rivals_box)
        if found is None:
            for tile in self._tiles:
                tile.update_values(self.NO_VALUE, "once the week has priced games and you're in the standings")
            self.games_note.setText("Nothing to weigh yet: the week needs betting lines (Update lines on My picks), "
                                    "and the season needs a scored week.")
            self.rivals_note.setText("")
            return
        self._tiles_for(found)
        self._games_for(found)
        self._rivals_for(found)

    # ---- the tiles ---------------------------------------------------------------------------
    def _tiles_for(self, r: leverage.Report) -> None:
        leader = next((v for v in r.rivals if v.gap > 0), None)
        behind = max((v.gap for v in r.rivals), default=0)
        where = (f"{r.wins} wins, {self._ordinal(r.place)}"
                 + (f", {behind} behind {leader.name}" if leader and behind > 0 else ", in front"))
        self.tile_title.update_values(_odds(r.title), f"with {MODEL_NAME}'s card\n{where}",
                                      "good" if r.place == 1 else "")
        self.tile_top3.update_values(_odds(r.top3), f"with {MODEL_NAME}'s card\n{r.weeks_left} weeks to play, this one included")
        aim = leverage.AIM_NAMES[r.aim]
        if not r.flips:
            self.tile_chase.update_values(
                f"{MODEL_NAME}'s card",
                f"no game turned over adds anything to your odds of {aim}\n"
                + ("with this many weeks left, steady points are worth more" if r.weeks_left > 6 else
                   "the coaches above you are already on your sides"))
        else:
            cost = r.card_hits - r.chase_hits
            names = ", ".join(p.other for p in r.flips)
            self.tile_chase.update_values(
                f"Turn {len(r.flips)}",
                f"{names}: {_pts(r.gain)} on {aim}\nfor {cost:.1f} fewer games expected right",
                "good" if r.gain >= 0.005 else "")
        open_games = [p for p in r.picks if not p.decided]
        if open_games:
            lever = max(open_games, key=lambda p: abs(p.worth(r.aim)))
            self.tile_lever.update_values(
                lever.label,
                f"the other side would be {_pts(lever.worth(r.aim))} on {aim}\n"
                f"{MODEL_NAME} takes {lever.pick} at {lever.chance:.0%}; the pool is {lever.crowd:.0%} on it")
        else:
            self.tile_lever.update_values("None", "every game this week is already decided")

    @staticmethod
    def _ordinal(n: int) -> str:
        return f"{n}{'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"

    # ---- the games ---------------------------------------------------------------------------
    def _games_for(self, r: leverage.Report) -> None:
        leader = next((v.name for v in r.rivals if v.gap > 0), r.rivals[0].name if r.rivals else "")
        # The cheapest flips first: those are the ones worth a thought.
        games = sorted(r.picks, key=lambda p: (p.decided, -p.worth(r.aim)))
        rows, tones, tips = [], {}, {}
        for i, p in enumerate(games):
            on_other = p.split.get(leader)
            rows.append([
                p.label, p.pick, f"{p.chance:.0%}" if not p.decided else ("won" if p.chance else "lost"),
                f"{p.crowd:.0%}",
                "played" if p.decided else _pts(p.title_flipped - p.title),
                "played" if p.decided else _pts(p.top3_flipped - p.top3),
                "" if on_other is None or p.decided else
                ("other side" if on_other == 1 else "same side") if r.field_known else f"{on_other:.0%} other",
                p.other if p.in_chase else "",
            ])
            for col, worth in ((COL_TITLE, p.title_flipped - p.title), (COL_TOP3, p.top3_flipped - p.top3)):
                if not p.decided:
                    tones[(i, col)] = "good" if worth >= NOTICE else "muted" if abs(worth) < 0.002 else ""
            if p.in_chase:
                tones[(i, COL_CHASE)] = "good"
            tips[(i, COL_POOL)] = ("Counted off this week's pick sheet" if r.field_known
                                   else "Expected, from how this pool usually splits on a game like it")
            tips[(i, COL_TITLE)] = f"Your title odds with {p.other} instead, the rest of the card kept: " \
                                   f"{_odds(p.title_flipped)} (now {_odds(p.title)})"
            if on_other is not None:
                tips[(i, COL_LEADER)] = (f"{leader} took {p.other}" if on_other == 1 else
                                         f"{leader} took {p.pick}" if on_other == 0 else
                                         f"Chance {leader} takes {p.other}")
        model = TableModel(
            GAME_HEADERS, rows, palette=self.palette,
            numeric_columns={COL_CHANCE, COL_POOL, COL_TITLE, COL_TOP3, COL_LEADER},
            sort_values={COL_TITLE: [p.title_flipped - p.title for p in games],
                         COL_TOP3: [p.top3_flipped - p.top3 for p in games],
                         COL_CHANCE: [p.chance for p in games], COL_POOL: [p.crowd for p in games],
                         COL_LEADER: [p.split.get(leader, -1) for p in games]},
            tones=tones, tooltips=tips, bold_columns={COL_PICK},
        )
        view, _ = make_table(model, stretch_column=COL_GAME, row_height=28)
        self.games_box.addWidget(view)
        self.games_card.set_title(f"Every game, by what it does for your season - week {r.week}")
        source = ("everyone's real picks from this week's sheet" if r.field_known
                  else "everyone else's picks drawn from how this pool usually splits")
        self.games_note.setText(
            f"The two 'Other side' columns are how your odds change if you take the other team in that game "
            f"and keep the rest of {MODEL_NAME}'s card. A game where you and the leader are on the same side "
            f"can't change the gap between you, however it goes. Worked out from {r.simulations:,} simulated "
            f"seasons: this week from {MODEL_NAME}'s chances and {source}, the weeks after from each coach's own "
            f"scores (as Projections does). The chase card turns over whichever game helps most, one at a time, "
            f"until none does. It never changes your card.")

    # ---- the lined games ---------------------------------------------------------------------
    def _lined_for(self, season) -> None:
        from ... import analytics
        from ...pool import linedgames
        self.clear_layout(self.lined_box)
        week = analytics.upcoming_week(season)
        try:
            rows_ = linedgames.board(season, week)
            count = linedgames.count(season)
        except Exception as exc:  # noqa: BLE001 - the page without this card's table
            self.lined_note.setText(f"The lined games couldn't be worked out ({type(exc).__name__}).")
            return
        self.lined_card.set_title(f"Lined games - the favourite has to clear the pool's line - week {week}")
        expected = any(r.expected for r in rows_)
        rows, tones, tips = [], {}, {}
        for i, r in enumerate(rows_):
            rows.append([
                r.matchup, f"{r.favourite} by {r.line:g}" + (" (expected)" if r.expected else ""),
                "" if r.market is None else f"by {r.market:g}" if r.market >= 0
                else f"{r.underdog} by {-r.market:g}",
                "" if r.gap is None else f"{r.gap:+.1f}",
                "" if r.cover is None else f"{r.cover:.0%}",
                r.pick + (" (played)" if r.played else ""), "" if r.chance is None else f"{r.chance:.0%}",
                "" if r.crowd is None else f"{r.crowd:.0%}",
            ])
            if r.gap is not None:
                tones[(i, 3)] = "bad" if r.gap <= -1 else "good" if r.gap >= 1 else "muted"
            if r.pick and not r.on_favourite:
                tones[(i, 5)] = "good" if (r.crowd or 0) >= 0.6 else ""
            tips[(i, 1)] = (f"{r.favourite} must win by {r.need} or more; by {r.need - 1} or less and "
                            f"{r.underdog} are credited."
                            + (" The commissioner's line isn't in yet: this is the next whole number above "
                               "the spread, as he usually posts." if r.expected else ""))
            tips[(i, 3)] = "The market's margin less the pool's line: below zero, the pool asks for more than the market expects"
            tips[(i, 4)] = "The chance the favourite wins by enough, from the market's number alone"
            tips[(i, 7)] = ("Counted off this week's pick sheet" if r.crowd_known
                            else "Expected, from how this pool usually splits on a lined game")
        if rows:
            model = TableModel(LINED_HEADERS, rows, palette=self.palette, numeric_columns={3, 4, 6, 7},
                               sort_values={3: [r.gap if r.gap is not None else 0.0 for r in rows_],
                                            4: [r.cover or 0.0 for r in rows_], 6: [r.chance or 0.0 for r in rows_],
                                            7: [r.crowd or 0.0 for r in rows_]},
                               tones=tones, tooltips=tips, bold_columns={5})
            view, _ = make_table(model, stretch_column=0, row_height=28)
            self.lined_box.addWidget(view)
        lead = ("No game this week carries a pool line." if not rows else
                "The commissioner's lines aren't in yet, so the ones shown are the lines he usually posts "
                "(the next whole number above the spread). " if expected else "")
        self.lined_note.setText(
            lead + (" " if lead and not lead.endswith(" ") else "")
            + "A lined favourite has to win by at least the line, and the line is set at or above the spread - "
            "so over 2,000 past games the favourite was credited 47-48% of the time, while this pool puts about "
            "70% of its picks on it. That makes a lined underdog a pick that is slightly better than even and "
            f"against most of the field. {MODEL_NAME}'s side here is the one on its card; nothing on this page "
            "changes it. " + count.sentence())

    # ---- the rivals --------------------------------------------------------------------------
    def _rivals_for(self, r: leverage.Report) -> None:
        rows, tones = [], {}
        for i, v in enumerate(r.rivals):
            gap = "level" if v.gap == 0 else f"{v.gap} ahead" if v.gap > 0 else f"{-v.gap} behind"
            rows.append([v.name, str(v.wins), gap, _odds(v.title), f"{v.differ:.1f}"])
            tones[(i, 2)] = "bad" if v.gap > 0 else "good" if v.gap < 0 else ""
        model = TableModel(RIVAL_HEADERS, rows, palette=self.palette, numeric_columns={1, 3, 4},
                           sort_values={1: [v.wins for v in r.rivals], 2: [v.gap for v in r.rivals],
                                        3: [v.title for v in r.rivals], 4: [v.differ for v in r.rivals]},
                           tones=tones, bold_columns={0})
        view, _ = make_table(model, stretch_column=0, row_height=28)
        self.rivals_box.addWidget(view)
        self.rivals_note.setText(
            f"The coaches most likely to take the title from you, with your card as {MODEL_NAME}'s. "
            f"'Games on the other side' is how many of this week's picks they're "
            + ("on the other side of yours, from the pick sheet." if r.field_known else
               "expected to be on the other side of yours. Only those games can change the gap."))
