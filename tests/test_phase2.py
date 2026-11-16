"""What each card would have won, the lined-game board and count, and the games where
Deadeye and the line alone differed (acql/pool/cardrecord.py, linedgames.py, acql/model/disagree.py)."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from acql import analytics, store  # noqa: E402
from acql.models import Game, PlayerWeek, Season, Week  # noqa: E402
from acql.pool import cardrecord, cards, linedgames  # noqa: E402
from acql.ui.pages import base as _pagebase  # noqa: E402

_TEST_LOG = Path(tempfile.mkdtemp(prefix="acql-log-test-")) / _pagebase.LOG_NAME
_pagebase.log_path = lambda: _TEST_LOG


def week_of(results, totals, mine=("A", "A", "B", "A"), regular=3, total=4):
    """Four games, home side A..D against W..Z; `results` names each credited side."""
    games = [Game(i + 1, home=h, away=a, winner=w) for i, (h, a, w) in
             enumerate(zip("ABCD", "WXYZ", results))]
    lines = {name: PlayerWeek(name, 5, regular_wins=score - 1, total_wins=score) for name, score in totals.items()}
    lines["me"] = PlayerWeek("me", 5, regular_wins=regular, total_wins=total)
    return Week(5, games=games, lines=lines)


def snapshot(plain, planned=None, at=100.0, rebuilt=False):
    label = {i + 1: f"{a} @ {h}" for i, (h, a) in enumerate(zip("ABCD", "WXYZ"))}
    return cards.Snapshot(at=at, take=dict(plain), chance={}, label=label, plain=dict(plain),
                          planned=dict(planned or {}), rebuilt=rebuilt)


class CardRecord(unittest.TestCase):
    def setUp(self):
        self.season = Season()
        self.season.weeks[5] = week_of("ABCD", {"x": 5, "y": 3, "z": 3})

    def row(self, snap, lock=200.0):
        return cardrecord.week_row(self.season, 5, "me", snap, lock)

    def test_your_card_is_your_official_week(self):
        row = self.row(snapshot({1: "A", 2: "B", 3: "C", 4: "D"}))
        mine = row.cards[cardrecord.YOURS]
        paid = analytics.week_payouts(self.season.weeks[5])
        owed = analytics.week_owed(self.season.weeks[5])
        self.assertEqual((mine.regular, mine.total, mine.place), (3, 4, 2))
        self.assertEqual((mine.paid, mine.owed), (paid.get("me", 0.0), owed["me"]))       # the pool's own sums
        self.assertEqual(mine.net, -1.0)

    def test_only_the_game_picks_differ(self):
        # the likeliest card has all four; with your one Big Loser point that is 5, level with x
        row = self.row(snapshot({1: "A", 2: "B", 3: "C", 4: "D"}, planned={1: "W", 2: "X", 3: "C", 4: "D"}))
        best, long_shot = row.cards[cardrecord.LIKELIEST], row.cards[cardrecord.LONG_SHOT]
        self.assertEqual((best.regular, best.total, best.place, best.tied), (4, 5, 1, 1))
        self.assertEqual(best.paid, 2.0)                    # y and z are 2 behind each: a pot of 4, shared with x
        self.assertEqual((long_shot.regular, long_shot.total, long_shot.place), (2, 3, 2))
        self.assertEqual(long_shot.net, -2.0)
        self.assertEqual(row.best_other, 5)

    def test_a_card_kept_late_or_rebuilt_is_not_the_record(self):
        picks = {1: "A", 2: "B", 3: "C", 4: "D"}
        self.assertEqual(self.row(snapshot(picks, at=100.0)).status, cardrecord.RECORD)
        self.assertEqual(self.row(snapshot(picks, at=300.0)).status, cardrecord.LATE)
        self.assertEqual(self.row(snapshot(picks, rebuilt=True)).status, cardrecord.REBUILT)
        rec = cardrecord.Record([self.row(snapshot(picks, at=100.0)), self.row(snapshot(picks, rebuilt=True))])
        self.assertEqual(rec.totals(cardrecord.LIKELIEST).weeks, 2)
        self.assertEqual(rec.totals(cardrecord.LIKELIEST, record_only=True).weeks, 1)
        self.assertIn("too few to tell the cards apart", rec.sentence())
        self.assertIn("not a record", cardrecord.Record([self.row(snapshot(picks, rebuilt=True))]).sentence())

    def test_no_card_no_row(self):
        self.assertIsNone(cardrecord.week_row(self.season, 5, "nobody", snapshot({1: "A"}), 200.0))
        self.assertEqual(cardrecord.record(self.season, None).rows, [])


class _Price:
    def __init__(self, game, base, margin=None):
        self.game, self.base, self.margin = game, base, base if margin is None else margin
        self.sd, self.source, self.spread, self.edge, self.typed = analytics.SPREAD_SD, "Vegas", None, None, False

    def prediction(self):
        return analytics.predict_margin(self.game, self.margin)


class LinedGames(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        store.use(Path(self.tmp.name) / "t.db")
        self.season = Season()

    def tearDown(self):
        store.use(None)
        self.tmp.cleanup()

    def prices(self, bases):
        return lambda season, week, games, ctx=None: [_Price(g, bases.get(g.index)) for g in games]

    def test_before_the_sheet_the_usual_line_stands_in(self):
        from acql.model import pricing
        self.season.weeks[9] = Week(9, games=[Game(1, home="Buffalo", away="Miami"), Game(2, home="Dallas", away="Denver"),
                                              Game(3, home="Chicago", away="Detroit")])
        with mock.patch.object(pricing, "price_week", self.prices({1: 7.0, 2: -9.5, 3: 3.0})), \
                mock.patch.object(pricing, "crowd_share", return_value=0.7):
            rows = linedgames.board(self.season, 9)
        self.assertEqual([(r.favourite, r.line, r.expected) for r in rows], [("Buffalo", 8.0, True), ("Denver", 10.0, True)])
        self.assertEqual([r.gap for r in rows], [-1.0, -0.5])          # a whole-number spread plus one; a half rounded up
        self.assertEqual(rows[0].pick, "Miami")                        # needs 8, expected to win by 7: the underdog
        self.assertFalse(rows[0].on_favourite)
        self.assertAlmostEqual(rows[0].cover, analytics.cover_chance(7.0, 8))

    def test_once_his_lines_are_in_none_is_invented(self):
        from acql.model import pricing
        self.season.weeks[9] = Week(9, games=[Game(1, home="Buffalo", away="Miami", line=7.0, line_favourite="Buffalo"),
                                              Game(2, home="Dallas", away="Denver")])
        with mock.patch.object(pricing, "price_week", self.prices({1: 9.0, 2: -9.5})), \
                mock.patch.object(pricing, "crowd_share", return_value=0.7):
            rows = linedgames.board(self.season, 9)
        self.assertEqual([(r.index, r.expected, r.gap) for r in rows], [(1, False, 2.0)])   # game 2 was left straight
        self.assertEqual((rows[0].pick, rows[0].on_favourite), ("Buffalo", True))

    def test_the_season_is_counted_on_the_real_lines(self):
        from acql.model import pricing
        games = [Game(1, home="Buffalo", away="Miami", line=8.0, line_favourite="Buffalo", winner="Miami"),      # market 7: rule takes Miami
                 Game(2, home="Dallas", away="Denver", line=7.0, line_favourite="Dallas", winner="Dallas"),      # market 9: rule takes Dallas
                 Game(3, home="Chicago", away="Detroit", line=7.0, line_favourite="Chicago", winner="Detroit"),  # market 9: rule wrong
                 Game(4, home="Seattle", away="Arizona", winner="Seattle"),                                      # straight: not counted
                 Game(5, home="Houston", away="Tennessee", line=9.0, line_favourite="Houston")]                  # not played
        self.season.weeks[3] = Week(3, games=games)
        with mock.patch.object(pricing, "price_week", self.prices({1: 7.0, 2: 9.0, 3: 9.0, 4: 3.0, 5: 9.0})):
            found = linedgames.count(self.season)
            later = linedgames.count(self.season, first_week=4)
        self.assertEqual((found.games, found.favourite, found.underdog, found.rule), (3, 1, 2, 2))
        self.assertEqual((found.first_week, found.last_week, found.enough), (3, 3, False))
        self.assertIn("a count to read at 100", found.sentence())
        self.assertEqual(later.games, 0)


class Disagreements(unittest.TestCase):
    def test_only_the_games_where_the_side_changes_are_listed(self):
        from acql.model import disagree, predictions, pricing
        games = [Game(1, home="Buffalo", away="Miami", winner="Miami"),          # line: Buffalo by 1; models make it Miami
                 Game(2, home="Dallas", away="Denver", winner="Dallas"),         # both Dallas
                 Game(3, home="Chicago", away="Detroit")]                        # they differ, not played yet
        season = Season()
        season.weeks[4] = Week(4, games=games)
        made = {1: (1.0, -1.0), 2: (4.0, 5.0), 3: (-2.0, 1.5)}
        with mock.patch.object(predictions, "stored_weeks", return_value={4: ["x"]}), \
                mock.patch.object(pricing, "context", return_value=None), \
                mock.patch.object(pricing, "price_week",
                                  lambda s, w, g, ctx=None: [_Price(x, *made[x.index]) for x in g]):
            found = disagree.ledger(season)
        self.assertEqual(found.compared, 2)                                       # the finished games
        self.assertEqual([(r.index, r.line_side, r.model_side) for r in found.rows],
                         [(1, "Buffalo", "Miami"), (3, "Detroit", "Chicago")])
        self.assertEqual((found.model_right, found.line_right, len(found.decided)), (1, 0, 1))
        self.assertIn("different sides in 1", found.sentence())
        self.assertIn("1 more is still to be played", found.sentence())


class Comparison(unittest.TestCase):
    """Is the model working: every source read the same way round, the two questions kept apart."""

    def setUp(self):
        import json
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        (root / "training" / "record").mkdir(parents=True)
        (root / "training" / "latest").mkdir()
        (root / "training" / "prereg").mkdir()
        (root / "training" / "overnight" / "2026-11-20").mkdir(parents=True)
        (root / "training" / "record" / "latest.json").write_text(json.dumps({"made": 1.0, "tracks": {"record": {
            "acql": {"games": 80, "weeks": 6, "deadeye": {"right": 47}, "market": {"right": 49},
                     "deadeye_vs_market": {"edge": -0.0064, "low": -0.0138, "high": 0.0009}},
            "probability": {"games": 66, "weeks": 5, "deadeye": {"right": 46}, "market": {"right": 48},
                            "deadeye_vs_market": {"edge": -0.0022, "low": -0.0106, "high": 0.0063}}}}}))
        line = {"all": {"games": 6128, "edge": 0.0004, "low": -0.0005, "high": 0.0014, "right": 3601, "in_use_right": 3593}}
        (root / "training" / "latest" / "verdict.json").write_text(json.dumps(
            {"made": 2.0, "archive": {"challengers": {"Betting line only": line}}, "this_season": {"challengers": {}}}))
        (root / "training" / "prereg" / "latest.json").write_text(json.dumps({"made": 3.0, "plans": [
            {"id": "market-only-1", "games": 160, "edge": 0.02, "low": 0.011, "high": 0.029, "call": "x"}]}))
        (root / "training" / "overnight" / "2026-11-20" / "status.json").write_text(json.dumps({"finished": 4.0, "stages": {
            "locks": {"tracks": {"acql": {"games": 15, "weeks": 1, "nominee": None, "why": "w"}}}}}))
        self.patch = mock.patch("acql.model.comparison.data_dir", return_value=root)
        self.patch.start()

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_every_row_reads_as_deadeyes_lead(self):
        from acql.model import comparison
        found = comparison.build()
        acql = {r.kind: r for r in found.rows[comparison.ACQL]}
        self.assertEqual((acql["record"].edge, acql["record"].reading), (-0.0064, "cannot be told apart"))
        self.assertEqual((acql["archive"].edge, acql["archive"].low, acql["archive"].high), (-0.0004, -0.0014, 0.0005))
        self.assertEqual(acql["archive"].picks, "3593 v 3601")                 # Deadeye's first, the line's second
        self.assertEqual((acql["test"].edge, acql["test"].low), (-0.02, -0.029))
        self.assertEqual(acql["test"].reading, "the line ahead")              # 160 games: no "under 150" caveat
        self.assertEqual(acql["locked"].reading, "1 week of the 10 needed")
        self.assertEqual([r.kind for r in found.rows[comparison.PROBABILITY]], ["record"])   # never mixed in
        self.assertIn("80 games", found.headline())
        self.assertIn("cannot be told apart", found.headline())

    def test_a_damaged_file_is_left_out(self):
        from acql.model import comparison
        (Path(self.tmp.name) / "training" / "latest" / "verdict.json").write_text("{not json")
        found = comparison.build()
        self.assertNotIn("archive", {r.kind for r in found.rows[comparison.ACQL]})
        self.assertIn("record", {r.kind for r in found.rows[comparison.ACQL]})


if __name__ == "__main__":
    unittest.main()
