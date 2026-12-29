"""Tests for bin/todo. Run: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

TODO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bin", "todo")


class TodoTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)

    def run_todo(self, *args, stdin=None, code=0):
        p = subprocess.run([sys.executable, "-I", "-S", TODO, *args], input=stdin, capture_output=True, text=True,
                           env={**os.environ, "SESSION_INBOX_HOME": self.dir.name})
        self.assertEqual(p.returncode, code, p.stdout + p.stderr)
        return p.stdout if code == 0 else p.stderr

    def items(self, *args):
        return json.loads(self.run_todo("list", "--json", *args))

    def apply(self, batch, code=0):
        out = self.run_todo("apply", "--source", "overview", stdin=json.dumps(batch), code=code)
        return json.loads(out) if code == 0 else out

    def test_add_and_status_changes(self):
        self.run_todo("add", "Ask the server team", "--type", "do", "--cwd", "/x/app")
        it = self.items()[0]
        self.assertEqual((it["status"], it["project"], it["source"]), ("open", "app", "user"))
        self.run_todo("later", it["id"])
        self.assertEqual(self.items()[0]["status"], "later")
        self.run_todo("done", it["id"][:4])
        self.assertEqual(self.items(), [])
        self.assertEqual(self.items("--all")[0]["status"], "done")
        self.run_todo("reopen", it["id"])
        self.assertEqual(self.items()[0]["status"], "open")

    def test_apply_skips_existing_and_done_items(self):
        self.assertEqual(len(self.apply({"add": [{"title": "Start the fix"}, {"title": "start the FIX!"}]})["added"]), 1)
        self.run_todo("done", self.items()[0]["id"])
        res = self.apply({"add": [{"title": "Start the fix"}]})
        self.assertEqual((res["added"], res["skipped"][0]["reason"]), ([], "exists, status done"))
        self.assertEqual(self.items(), [])

    def test_apply_updates_but_never_changes_status(self):
        self.apply({"add": [{"title": "A"}]})
        i = self.items()[0]["id"]
        self.run_todo("later", i)
        self.apply({"update": [{"id": i, "why": "new facts", "due": "2027-01-05"}]})
        it = self.items()[0]
        self.assertEqual((it["why"], it["due"], it["status"]), ("new facts", "2027-01-05", "later"))
        self.assertIn("unknown field", self.apply({"update": [{"id": i, "status": "done"}]}, code=1))

    def test_bad_batch_changes_nothing(self):
        for bad in ({"title": ""}, {"title": "x", "url": "file:///etc/passwd"}, {"title": "x", "due": "5 Jan"},
                    {"title": "x", "type": "maybe"}, {"title": "x", "session_id": "../a"}, {"title": "x", "priority": 9}):
            self.apply({"add": [{"title": "good"}, bad]}, code=1)
        self.apply({"add": [{"title": "good"}], "update": [{"id": "deadbeef"}]}, code=1)
        self.assertEqual(self.items(), [])

    def test_order_is_due_then_priority(self):
        self.apply({"add": [{"title": "low", "priority": 3}, {"title": "high", "priority": 1}, {"title": "dated", "due": "2027-01-05"}]})
        self.assertEqual([i["title"] for i in self.items()], ["dated", "high", "low"])

    def test_parallel_adds_do_not_duplicate_or_lose_items(self):
        with ThreadPoolExecutor(6) as ex:
            list(ex.map(lambda n: self.run_todo("add", "item %d" % (n % 6)), range(18)))
        self.assertEqual(sorted(i["title"] for i in self.items()), ["item %d" % n for n in range(6)])

    def test_ids_cannot_escape_the_folder(self):
        self.assertIn("no item", self.run_todo("done", "../../x", code=1))


if __name__ == "__main__":
    unittest.main()
