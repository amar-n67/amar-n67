"""Cloud-only regression checks: synthetic API responses, no credentials or network."""
import importlib.util
from pathlib import Path
import re
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("activity", Path(__file__).with_name("update_activity.py"))
activity = importlib.util.module_from_spec(spec)
spec.loader.exec_module(activity)

class ActivityTests(unittest.TestCase):
    def test_pagination_and_new_repository_discovery(self):
        def repo(name, private=False, owner="amar-n67"):
            return {"name": name, "private": private, "owner": {"login": owner}, "fork": False}
        calls = []
        def api(path, params):
            calls.append(params["page"])
            return [repo("project-" + str(i)) for i in range(100)] if params["page"] == 1 else [repo("new-project"), repo("private", True), repo("foreign", owner="someone-else")]
        with patch.object(activity, "api", side_effect=api):
            result = activity.discover()
        self.assertEqual(calls, [1, 2])
        self.assertEqual(len(result), 101)
        self.assertIn("new-project", [r["name"] for r in result])

    def test_all_branches_and_unique_commit_shas(self):
        def pages(path, **params):
            if path.endswith("/branches"):
                return iter([{"commit": {"sha": "tip-one"}}, {"commit": {"sha": "tip-two"}}])
            if path.endswith("/commits"):
                shas = ["shared", "a"] if params["sha"] == "tip-one" else ["shared", "new-on-second-branch"]
                return iter({"sha": sha, "commit": {"committer": {"date": "2026-12-02T01:00:00Z"}}} for sha in shas)
            return iter([])
        with patch.object(activity, "pages", side_effect=pages):
            row = activity.collect({"name": "new-project", "private": False})
        self.assertEqual(row[1], {"shared", "a", "new-on-second-branch"})
        self.assertEqual(row[2], 2)

    def test_global_deduplication_and_commit_provenance(self):
        rows = [("one", {"shared", "a"}, 1, "2026-12-01T23:00:00Z", 0, 0, 0, 0, "a"),
                ("two", {"shared", "b"}, 1, None, 0, 0, 0, 0, None)]
        rendered = activity.render(rows)
        self.assertIn("3 unique commits", rendered)
        self.assertIn("/commit/a", rendered)
        self.assertIn("02 December 2026, 04:30:00 IST", rendered)

    def test_independent_project_and_fork_dropdowns(self):
        repositories = [{"name": "HospitalFlow", "fork": False},
                        {"name": "showTime", "fork": False},
                        {"name": "amar-n67", "fork": False},
                        {"name": "learn-ai", "fork": True, "pushed_at": "2026-12-01T23:00:00Z"}]
        rendered = activity.render([], repositories=repositories)
        sections = re.findall(r"<details>(.*?)</details>", rendered, re.S)
        self.assertEqual(len(sections), 2)
        self.assertIn("[HospitalFlow]", sections[0])
        self.assertNotIn("[learn-ai]", sections[0])
        self.assertNotIn("[amar-n67]", sections[0])
        self.assertIn("[learn-ai]", sections[1])
        self.assertIn("02 December 2026, 04:30:00 IST", sections[1])

    def test_pull_time_and_preserved_readme(self):
        section = activity.render([], pulled_at=datetime(2026, 12, 1, 23, 0, tzinfo=timezone.utc))
        self.assertIn("02 December 2026, 04:30:00 IST", section)
        original = "keep before\n" + activity.START + "\nold\n" + activity.END + "\nkeep after"
        self.assertEqual(activity.replace(original, section), "keep before\n" + section + "\nkeep after")
        with self.assertRaises(ValueError):
            activity.replace("missing markers", section)

    def test_private_metadata_cannot_be_collected(self):
        with self.assertRaises(RuntimeError):
            activity.collect({"name": "private", "private": True})

if __name__ == "__main__":
    unittest.main()
