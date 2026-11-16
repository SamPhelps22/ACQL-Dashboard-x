"""The locked snapshot GitHub sends the emails from (acql/site/snapshot.py)."""

import json
import os
import sys
import tempfile
import time
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from acql import store  # noqa: E402
from acql.site import snapshot  # noqa: E402
from acql.ui.pages import base as _pagebase  # noqa: E402

# Log lines go to a scratch file, never the real data/acql-log.txt.
_TEST_LOG = Path(tempfile.mkdtemp(prefix="acql-log-test-")) / _pagebase.LOG_NAME
_pagebase.log_path = lambda: _TEST_LOG


class Lock(unittest.TestCase):
    def test_round_trip_and_tamper(self):
        key = os.urandom(32)
        plain = os.urandom(5000) + b"\0" * 300
        blob = snapshot.lock(plain, key)
        self.assertNotIn(plain[:64], blob)
        self.assertEqual(snapshot.unlock(blob, key), plain)
        with self.assertRaises(snapshot.SnapshotError):
            snapshot.unlock(blob[:-1] + bytes([blob[-1] ^ 1]), key)
        with self.assertRaises(snapshot.SnapshotError):
            snapshot.unlock(blob, os.urandom(32))

    def test_key_text(self):
        key = os.urandom(32)
        self.assertEqual(snapshot.parse_key(key.hex().upper()), key)
        with self.assertRaises(snapshot.SnapshotError):
            snapshot.parse_key("too short")


class Schedule(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        store.use(Path(self.tmp.name) / "t.db")

    def tearDown(self):
        store.use(None)
        self.tmp.cleanup()

    def at(self, *when):
        return time.mktime((*when, 0, 0, -1))

    def test_due_once_a_day_in_its_window(self):
        tue = (2026, 10, 27)
        self.assertEqual(snapshot.due(self.at(*tue, 11, 50, 0)), [])
        self.assertEqual(snapshot.due(self.at(*tue, 12, 41, 0)), ["email"])
        store.put("cloudrun", "email:2026-10-27", 1.0)
        self.assertEqual(snapshot.due(self.at(*tue, 13, 41, 0)), [])
        self.assertEqual(snapshot.due(self.at(2026, 10, 25, 9, 41, 0)), ["brief"])
        self.assertEqual(snapshot.due(self.at(2026, 10, 26, 12, 41, 0)), [])     # Monday

    def test_pc_steps_aside_only_when_switched_on(self):
        now = 1_794_800_000.0
        self.assertFalse(snapshot.pc_should_skip("x", now))
        store.put("settings", "cloud", {"sending": True, "last_upload": now - 3600})
        self.assertTrue(snapshot.pc_should_skip("x", now))

    def test_pc_sends_when_githubs_copy_is_stale(self):
        now = 1_794_800_000.0
        store.put("settings", "cloud", {"sending": True, "last_upload": now - snapshot.STALE_COPY_S - 60})
        self.assertFalse(snapshot.pc_should_skip("the card email", now))      # three weeks of this, 2026-10-24 to 11-14
        store.put("settings", "cloud", {"sending": True})
        self.assertFalse(snapshot.pc_should_skip("the card email", now))      # never uploaded at all
        log = _TEST_LOG.read_text(encoding="utf-8")
        self.assertIn("this PC sends the card email itself", log)
        self.assertIn("has never been uploaded", log)

    def test_carry_keeps_earlier_sends(self):
        store.put("alerts", "sent:deadline:2026:8", 5.0)
        path = Path(self.tmp.name) / "c.json"
        snapshot.export_carried(path)
        store.delete("alerts")
        self.assertEqual(snapshot.merge_carried(path), 1)
        self.assertEqual(store.get("alerts", "sent:deadline:2026:8"), 5.0)


class DatabaseCopy(unittest.TestCase):
    """The copy GitHub gets holds no sealed secret, wherever one was kept."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        store.use(Path(self.tmp.name) / "source.db")

    def tearDown(self):
        store.use(None)
        self.tmp.cleanup()

    def copy(self):
        import sqlite3
        target = Path(self.tmp.name) / "copy.db"
        source = store.db_path()
        try:
            snapshot._db_copy(target)
        finally:
            store.use(source)                 # _db_copy leaves the store on its usual database
        conn = sqlite3.connect(str(target))
        try:
            return target, {(kind, key): json.loads(value)
                            for kind, key, value in conn.execute("SELECT kind, key, value FROM docs")}
        finally:
            conn.close()

    def test_a_sealed_value_in_any_shape_is_blanked(self):
        secret = "dpapi:" + "QUJDREVGR0g" * 6
        store.put("settings", "email", {"sender": "pool@example.com", "sealed_password": secret})
        store.put("settings", "anthropic_key", secret)                 # a bare sealed string (the 2026-10-24 fault)
        store.put("settings", "cloud", {"sending": True, "sealed_key": secret})
        store.put("odds", "key", "plain:" + "c2VjcmV0" * 4)
        store.put("feeds", "backup", {"keys": [{"name": "x", "token": secret}]})   # nested, another kind
        store.put("forecasts", "9", {"source": "file.csv", "games": [{"home": "A", "road": "B"}]})
        target, docs = self.copy()
        blob = target.read_bytes()
        self.assertNotIn(b"dpapi:", blob)
        self.assertNotIn(b"plain:", blob)
        self.assertEqual(docs[("settings", "anthropic_key")], "")
        self.assertEqual(docs[("settings", "email")], {"sender": "pool@example.com", "sealed_password": ""})
        self.assertEqual(docs[("settings", "cloud")], {"sending": True, "sealed_key": ""})      # the switch travels
        self.assertEqual(docs[("odds", "key")], "")
        self.assertEqual(docs[("feeds", "backup")], {"keys": [{"name": "x", "token": ""}]})
        self.assertEqual(docs[("forecasts", "9")]["games"], [{"home": "A", "road": "B"}])      # nothing else touched

    def test_the_real_database_is_left_alone(self):
        secret = "dpapi:" + "QUJDREVGR0g" * 6
        store.put("settings", "anthropic_key", secret)
        self.copy()
        self.assertEqual(store.get("settings", "anthropic_key"), secret)

    def test_words_that_only_look_like_a_mark_still_stop_the_upload(self):
        # not a sealed value (it doesn't start with the mark), so it isn't blanked - and the
        # last check, which looks at the whole file, refuses rather than guess
        store.put("notes", "n", "kept in plain: text")
        with self.assertRaises(snapshot.SnapshotError):
            self.copy()


class WhyFailed(unittest.TestCase):
    """The public log names the kind of failure, never an address or a subject."""

    def test_reasons(self):
        said = ("sunday brief not sent: Couldn't reach Gmail to send it (SMTPDataError: (550, "
                "b'rejected for sam@example.com')), after 3 tries.")
        self.assertEqual(snapshot.why_failed(said), "couldn't send through Gmail (SMTPDataError)")
        self.assertIn("sign-in", snapshot.why_failed("card email not sent: Gmail turned down the sign-in. ..."))
        self.assertEqual(snapshot.why_failed("sunday brief failed: KeyError('Week 7 picks')\nTraceback ..."),
                         "stopped with KeyError before sending")
        self.assertEqual(snapshot.why_failed(""), "no reason given")
        for text in (said, "sunday brief failed: KeyError('Week 7 picks')"):
            self.assertNotIn("@", snapshot.why_failed(text))
            self.assertNotIn("Week 7", snapshot.why_failed(text))


if __name__ == "__main__":
    unittest.main()
