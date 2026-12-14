import json
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from app import service, store


class CompleteTaskTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.data_file = Path(directory.name) / "tasks.json"
        self.tasks = [
            {"id": 1, "status": "open", "completed_at": None},
            {"id": 2, "status": "open", "completed_at": None},
        ]
        self.data_file.write_text(json.dumps(self.tasks), encoding="utf-8")
        patcher = patch.object(store, "DATA_FILE", self.data_file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_completion_persists_and_leaves_other_tasks_unchanged(self):
        result = service.complete_task(1)
        self.assertEqual(result["status"], "done")
        self.assertIsNotNone(datetime.fromisoformat(result["completed_at"]).tzinfo)
        self.assertEqual(service.get_task(1), result)
        stored = json.loads(self.data_file.read_text(encoding="utf-8"))
        self.assertEqual(stored, [result, self.tasks[1]])

    def test_missing_task_does_not_change_storage(self):
        original = self.data_file.read_bytes()
        self.assertIsNone(service.complete_task(999))
        self.assertEqual(self.data_file.read_bytes(), original)


class ListTasksTests(unittest.TestCase):
    def setUp(self):
        self.tasks = [
            {"id": 1, "title": "Launch recap", "description": "Internal summary", "status": "done"},
            {"id": 2, "title": "Workshop", "description": "Plan the LAUNCH session", "status": "open"},
            {"id": 3, "title": "Archive report", "description": "", "status": "open"},
        ]
        patcher = patch.object(service, "load_tasks", return_value=self.tasks)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_case_insensitive_substring_matches_title_and_description(self):
        self.assertEqual(service.list_tasks(q="aUnCh"), self.tasks[:2])

    def test_search_combines_with_status(self):
        self.assertEqual(service.list_tasks(status="open", q="LAUNCH"), [self.tasks[1]])
        self.assertEqual(service.list_tasks(status="done", q="launch"), [self.tasks[0]])

    def test_no_match_returns_empty_list(self):
        self.assertEqual(service.list_tasks(q="missing"), [])

    def test_omitting_search_preserves_existing_behavior(self):
        self.assertEqual(service.list_tasks(), self.tasks)
        self.assertEqual(service.list_tasks(status="open"), self.tasks[1:])


if __name__ == "__main__":
    unittest.main()
