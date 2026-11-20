#!/usr/bin/env python3
"""Tests for the ACQL site puller (acql/feeds/poolsite.py).

Run from the project root:

    python tests/test_poolsite.py

Nothing goes online: every reply is made up, and the inbox is a temp folder.
The bodies are fake Excel files (the right first bytes, nothing real inside),
so the sheet readers are swapped for stand-ins where a week is needed.
"""

from __future__ import annotations

import email.message
import io
import sys
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from acql.feeds import poolsite
from acql.sources import discover

POSTED = "Fri, 06 Nov 2026 00:06:26 GMT"
FAKE_XLS = poolsite.XLS_MAGIC + b"made-up sheet one"
FAKE_XLS_2 = poolsite.XLS_MAGIC + b"made-up sheet two"


class _Reply(io.BytesIO):
    def __init__(self, body: bytes, last_modified: str = POSTED, status: int = 200):
        super().__init__(body)
        self.status = status
        self.headers = email.message.Message()
        if last_modified:
            self.headers["Last-Modified"] = last_modified


def _opener(*replies, seen=None):
    """An opener that hands back the replies in order (an Exception is raised)."""
    queue = list(replies)

    def open_url(request):
        if seen is not None:
            seen.append(request)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    return open_url


def _not_modified(url="http://x"):
    return urllib.error.HTTPError(url, 304, "Not Modified", {}, None)


class PullTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.inbox = Path(self.tmp.name) / "data" / "pool-inbox"
        self.week = mock.patch.object(poolsite, "_describe_picks",
                                      lambda p: ("picks week 9", "week 9 pick sheet, 35 coaches, 14 games", 9))
        self.week.start()

    def tearDown(self):
        self.week.stop()
        self.tmp.cleanup()

    def _pull(self, *replies, seen=None, kind="picks"):
        return poolsite.pull_one(kind, self.inbox, _opener(*replies, seen=seen), now=1793923586.0, check_stats=False)

    def test_a_new_sheet_is_saved_under_its_week_and_posting_time(self):
        r = self._pull(_Reply(FAKE_XLS))
        self.assertEqual(r["status"], "new")
        self.assertTrue(r["file"].startswith("picks week 9 - Nov 0"), r["file"])
        saved = self.inbox / r["file"]
        self.assertEqual(saved.read_bytes(), FAKE_XLS)
        self.assertFalse(list(self.inbox.glob(".incoming-*")), "the temp copy stays behind")
        self.assertIn("picks: new", (self.inbox / poolsite.LOG).read_text(encoding="utf-8"))

    def test_an_unchanged_file_is_not_downloaded_again(self):
        self._pull(_Reply(FAKE_XLS))
        seen = []
        r = self._pull(_not_modified(), seen=seen)
        self.assertEqual(r["status"], "unchanged")
        self.assertEqual(seen[0].get_header("If-modified-since"), POSTED)
        self.assertEqual(len(list(self.inbox.glob("*.xls"))), 1)

    def test_the_same_bytes_again_are_not_kept_twice(self):
        self._pull(_Reply(FAKE_XLS))
        r = self._pull(_Reply(FAKE_XLS, last_modified="Sat, 07 Nov 2026 10:00:00 GMT"))
        self.assertEqual(r["status"], "unchanged")
        self.assertEqual(len(list(self.inbox.glob("*.xls"))), 1)

    def test_a_new_copy_of_the_same_week_never_overwrites_the_old(self):
        first = self._pull(_Reply(FAKE_XLS))
        second = self._pull(_Reply(FAKE_XLS_2))           # same posting time, different bytes
        self.assertEqual(second["status"], "new")
        self.assertNotEqual(first["file"], second["file"])
        self.assertTrue(second["file"].endswith("(2).xls"), second["file"])
        self.assertEqual((self.inbox / first["file"]).read_bytes(), FAKE_XLS)

    def test_an_error_page_is_refused(self):
        r = self._pull(_Reply(b"<html>Not here</html>"))
        self.assertEqual(r["status"], "failed")
        self.assertFalse(list(self.inbox.glob("*.xls")))

    def test_a_site_that_is_down_fails_cleanly(self):
        r = self._pull(urllib.error.URLError("no route"))
        self.assertEqual(r["status"], "failed")
        self.assertIn("couldn't reach", r["summary"])
        r = self._pull(urllib.error.HTTPError("http://x", 404, "Not Found", {}, None))
        self.assertEqual(r["status"], "failed")
        self.assertIn("404", r["summary"])

    def test_stats_are_named_by_week_and_report_says_nothing_is_live(self):
        with mock.patch.object(poolsite, "_describe_stats", lambda p: ("stats week 9", "week 9 stats ACQL 2026", 9)):
            results = poolsite.pull(("stats",), self.inbox, _opener(_Reply(FAKE_XLS)), now=1793923586.0,
                                    check_stats=False)
        self.assertTrue(results[0]["file"].startswith("stats week 9 - "))
        latest = (self.inbox / poolsite.LATEST).read_text(encoding="utf-8")
        self.assertIn("Nothing is live yet", latest)

    def test_an_unreadable_pick_sheet_is_still_kept(self):
        self.week.stop()
        try:
            r = self._pull(_Reply(FAKE_XLS))
        finally:
            self.week.start()
        self.assertEqual(r["status"], "new")
        self.assertIn("couldn't be read", r["summary"])
        self.assertTrue((self.inbox / r["file"]).exists())

    def test_the_inbox_is_not_read_by_the_dashboard(self):
        self._pull(_Reply(FAKE_XLS))
        self.assertEqual(discover([self.inbox.parent]), [])

    def test_status_needs_no_network(self):
        self._pull(_Reply(FAKE_XLS))
        text = poolsite.status(self.inbox)
        self.assertIn("picks week 9", text)
        self.assertIn("stats ", text)


HOUR = 3600.0
KICK9 = 1_000_000.0            # week 9's first kickoff (made up)
STATS8 = KICK9 - 50 * HOUR     # week 8's stats due (Tuesday before)
STATS9 = KICK9 + 6 * 24 * HOUR


class TimingTests(unittest.TestCase):
    """The scheduled run: picks at first kickoff, stats 18h after the last game."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.inbox = Path(self.tmp.name) / "pool-inbox"
        self.patches = [
            mock.patch.object(poolsite, "_season", lambda now: 2026),
            mock.patch.object(poolsite, "current_week", lambda y, now: 9 if now >= KICK9 - 48 * HOUR else 8),
            mock.patch.object(poolsite, "picks_time", lambda y, w: {8: KICK9 - 7 * 24 * HOUR, 9: KICK9}[w]),
            mock.patch.object(poolsite, "stats_time", lambda y, w: {7: STATS8 - 7 * 24 * HOUR, 8: STATS8, 9: STATS9}[w]),
            mock.patch.object(poolsite, "_describe_picks", lambda p: ("picks week 9", "week 9", 9)),
            mock.patch.object(poolsite, "_describe_stats", lambda p: ("stats week 8", "week 8", 8)),
        ]
        for p in self.patches:
            p.start()
        # week 8 already kept for both
        self.inbox.mkdir(parents=True)
        poolsite._save_state(self.inbox, {"picks": {"week": 8, "checked_at": KICK9 - 7 * 24 * HOUR},
                                          "stats": {"week": 8, "checked_at": STATS8 + HOUR}})

    def tearDown(self):
        for p in self.patches:
            p.stop()
        self.tmp.cleanup()

    def _due(self, now):
        return {k: go for k, (_, _, go) in poolsite.plan(now, poolsite._load_state(self.inbox)).items()}

    def test_nothing_before_kickoff_and_no_network(self):
        self.assertEqual(self._due(KICK9 - 60), {"picks": False, "stats": False})
        self.assertEqual(poolsite.scheduled(self.inbox, _opener(), now=KICK9 - 60, check_stats=False), [])
        self.assertFalse((self.inbox / poolsite.LOG).exists(), "a run with nothing due writes nothing")

    def test_picks_are_pulled_at_first_kickoff_then_left_alone(self):
        results = poolsite.scheduled(self.inbox, _opener(_Reply(FAKE_XLS)), now=KICK9, check_stats=False)
        self.assertEqual([r["kind"] for r in results], ["picks"])
        self.assertEqual(results[0]["status"], "new")
        self.assertEqual(self._due(KICK9 + 2 * HOUR)["picks"], False)

    def test_a_sheet_not_up_yet_is_asked_for_every_30_minutes(self):
        with mock.patch.object(poolsite, "_describe_picks", lambda p: ("picks week 8", "week 8", 8)):
            poolsite.scheduled(self.inbox, _opener(_Reply(FAKE_XLS)), now=KICK9, check_stats=False)
        self.assertFalse(self._due(KICK9 + 15 * 60)["picks"])
        self.assertTrue(self._due(KICK9 + 31 * 60)["picks"])

    def test_stats_wait_18_hours_after_the_last_game(self):
        self.assertFalse(self._due(STATS9 - 60)["stats"])
        self.assertTrue(self._due(STATS9)["stats"])

    def test_the_last_game_comes_from_the_scoreboard(self):
        from acql.feeds import results
        for p in self.patches:
            p.stop()
        try:
            late = mock.Mock(kickoff=KICK9 + 4 * 24 * HOUR, called_off=False)
            early = mock.Mock(kickoff=KICK9, called_off=False)
            with mock.patch.object(results, "load", lambda y, w: [early, late]):
                self.assertEqual(poolsite.stats_time(2026, 9), KICK9 + 4 * 24 * HOUR + 3.5 * HOUR + 18 * HOUR)
            with mock.patch.object(results, "load", lambda y, w: []):
                # no scoreboard yet: Monday 8:15 pm Eastern stands in
                end = poolsite.last_game_end(2026, 9)
                self.assertEqual(time_of(end - 3.5 * HOUR), (1, 1, 15))   # Mon 8:15 pm EST = Tue 01:15 UTC
        finally:
            for p in self.patches:
                p.start()


def time_of(ts):
    import time as _t
    g = _t.gmtime(ts)
    return (g.tm_wday, g.tm_hour, g.tm_min)


if __name__ == "__main__":
    unittest.main(verbosity=1)
