"""
Unit tests for core coordinator functions.
Tests validate schema conformance and business logic.
"""

import unittest
import json
from datetime import datetime
from coordinator.core import (
    ingest_tasks, generate_meeting_agenda, generate_meeting_minutes,
    track_action_items, prioritize_followups, generate_weekly_summary,
    create_reminder
)
from coordinator.schemas import TaskStatus, Priority


class TestIngestTasks(unittest.TestCase):
    """Test task ingestion and validation"""

    def test_ingest_valid_tasks(self):
        """Test ingesting valid tasks"""
        tasks = [
            {
                "id": "t1",
                "title": "Test task",
                "status": "todo",
                "due_date": "2025-11-20T17:00:00Z",
                "owner": "alice"
            }
        ]
        result = ingest_tasks(tasks)

        self.assertIn("tasks", result)
        self.assertEqual(len(result["tasks"]), 1)
        self.assertEqual(result["tasks"][0]["title"], "Test task")
        self.assertIn("trace_id", result)

    def test_ingest_generates_ids(self):
        """Test that missing IDs are generated"""
        tasks = [{"title": "No ID task"}]
        result = ingest_tasks(tasks)

        self.assertEqual(len(result["tasks"]), 1)
        self.assertTrue(result["tasks"][0]["id"].startswith("task_"))

    def test_detect_unclear_fields(self):
        """Test detection of tasks with unclear/missing fields"""
        tasks = [
            {
                "id": "t1",
                "title": "Task with due but no owner",
                "due_date": "2025-11-20T17:00:00Z",
                "owner": None
            }
        ]
        result = ingest_tasks(tasks)

        self.assertGreater(len(result["ai_unclear_fields"]), 0)
        self.assertTrue(any("no owner" in msg.lower() for msg in result["ai_unclear_fields"]))


class TestMeetingAgenda(unittest.TestCase):
    """Test meeting agenda generation"""

    def test_generate_agenda(self):
        """Test basic agenda generation"""
        meeting_request = {
            "title": "Team Sync",
            "purpose": "Weekly sync",
            "date": "2025-11-20",
            "start_time": "09:00",
            "duration_minutes": 30,
            "participants": ["alice", "bob"],
            "owner": "alice",
            "proposed_items": ["Updates", "Risks"]
        }

        result = generate_meeting_agenda(meeting_request)

        self.assertIn("meeting_id", result)
        self.assertEqual(result["title"], "Team Sync")
        self.assertIn("agenda_items", result)
        # Should have: check-in, 2 proposed items, wrap-up
        self.assertGreaterEqual(len(result["agenda_items"]), 3)

    def test_agenda_respects_max_items(self):
        """Test that agenda respects max_items preference"""
        meeting_request = {
            "title": "Team Sync",
            "purpose": "Weekly sync",
            "date": "2025-11-20",
            "start_time": "09:00",
            "duration_minutes": 60,
            "participants": ["alice", "bob"],
            "owner": "alice",
            "proposed_items": ["Item " + str(i) for i in range(20)]
        }
        preferences = {"max_items": 5}

        result = generate_meeting_agenda(meeting_request, preferences)

        self.assertLessEqual(len(result["agenda_items"]), 5)

    def test_agenda_invalid_request(self):
        """Test error handling for invalid request"""
        invalid_request = {
            "title": "Incomplete meeting"
            # Missing required fields
        }

        result = generate_meeting_agenda(invalid_request)

        self.assertIn("error", result)


class TestMeetingMinutes(unittest.TestCase):
    """Test meeting minutes generation"""

    def test_generate_minutes_basic(self):
        """Test basic minutes generation"""
        notes = """
        Meeting notes:
        Decision: We decided to use React for the frontend.
        Alice will prepare the design by Nov 25.
        Bob will set up CI/CD by Nov 22.
        """
        context = {"today": "2025-11-15"}

        result = generate_meeting_minutes("meet_001", notes, context)

        self.assertEqual(result["meeting_id"], "meet_001")
        self.assertIn("summary", result)
        self.assertIn("decisions", result)
        self.assertIn("action_items", result)

    def test_extract_action_items(self):
        """Test extraction of action items from notes"""
        notes = "Alice will send report by Nov 20. Bob will review code by Nov 18."
        context = {"today": "2025-11-15"}

        result = generate_meeting_minutes("meet_002", notes, context, attendees=["Alice", "Bob"])

        self.assertGreater(len(result["action_items"]), 0)


class TestTrackActionItems(unittest.TestCase):
    """Test action item tracking"""

    def test_track_basic(self):
        """Test basic action item tracking"""
        action_items = [
            {
                "id": "ai1",
                "title": "Task 1",
                "status": "todo",
                "due_date": "2025-11-20T17:00:00Z",
                "owner": "alice"
            },
            {
                "id": "ai2",
                "title": "Task 2",
                "status": "done",
                "owner": "bob"
            }
        ]
        context = {"today": "2025-11-15"}

        result = track_action_items(action_items, context=context)

        self.assertIn("summary", result)
        self.assertEqual(result["summary"]["total"], 2)
        self.assertEqual(result["summary"]["completed"], 1)
        self.assertEqual(result["summary"]["open"], 1)

    def test_detect_overdue(self):
        """Test overdue detection"""
        action_items = [
            {
                "id": "ai1",
                "title": "Overdue task",
                "status": "todo",
                "due_date": "2025-11-10T17:00:00Z",
                "owner": "alice"
            }
        ]
        context = {"today": "2025-11-15"}

        result = track_action_items(action_items, context=context)

        self.assertEqual(result["summary"]["overdue"], 1)

    def test_apply_updates(self):
        """Test applying status updates"""
        action_items = [
            {"id": "ai1", "title": "Task", "status": "todo", "owner": "alice"}
        ]
        updates = [
            {"id": "ai1", "status": "done"}
        ]

        result = track_action_items(action_items, updates=updates)

        self.assertEqual(result["action_items"][0]["status"], "done")


class TestPrioritizeFollowups(unittest.TestCase):
    """Test action item prioritization"""

    def test_prioritize_basic(self):
        """Test basic prioritization"""
        action_items = [
            {
                "id": "ai1",
                "title": "High priority task",
                "status": "todo",
                "priority": "high",
                "due_date": "2025-11-16T17:00:00Z",
                "owner": "alice"
            },
            {
                "id": "ai2",
                "title": "Low priority task",
                "status": "todo",
                "priority": "low",
                "due_date": "2025-11-30T17:00:00Z",
                "owner": "bob"
            }
        ]
        context = {"today": "2025-11-15"}

        result = prioritize_followups(action_items, context)

        self.assertIn("prioritized_action_items", result)
        items = result["prioritized_action_items"]

        # High priority + due soon should score higher
        self.assertGreater(items[0]["score"], items[1]["score"])
        self.assertIn("priority_reason", items[0])

    def test_overdue_gets_highest_priority(self):
        """Test that overdue items get highest priority"""
        action_items = [
            {
                "id": "ai1",
                "title": "Overdue",
                "status": "todo",
                "due_date": "2025-11-10T17:00:00Z",
                "owner": "alice"
            },
            {
                "id": "ai2",
                "title": "Future",
                "status": "todo",
                "priority": "high",
                "due_date": "2025-12-01T17:00:00Z",
                "owner": "bob"
            }
        ]
        context = {"today": "2025-11-15"}

        result = prioritize_followups(action_items, context)
        items = result["prioritized_action_items"]

        # Overdue should be first
        self.assertEqual(items[0]["id"], "ai1")
        self.assertIn("overdue", items[0]["priority_reason"].lower())


class TestWeeklySummary(unittest.TestCase):
    """Test weekly summary generation"""

    def test_generate_summary(self):
        """Test basic weekly summary"""
        tasks = [
            {"id": "t1", "title": "Completed task", "status": "done"}
        ]
        action_items = [
            {"id": "ai1", "title": "Pending action", "status": "todo", "owner": "alice"}
        ]

        result = generate_weekly_summary(
            "proj_001",
            "2025-11-15",
            tasks,
            action_items
        )

        self.assertEqual(result["project_id"], "proj_001")
        self.assertEqual(result["week_start"], "2025-11-15")
        self.assertIn("progress_bullets", result)
        self.assertIn("top_risks", result)
        self.assertIn("recommendations", result)
        self.assertLessEqual(len(result["progress_bullets"]), 3)
        self.assertEqual(len(result["top_risks"]), 3)

    def test_identifies_risks(self):
        """Test risk identification"""
        action_items = [
            {"id": "ai1", "title": "Blocked task", "status": "blocked", "owner": "alice"},
            {"id": "ai2", "title": "Overdue", "status": "todo", "due_date": "2025-11-10T17:00:00Z", "owner": "bob"}
        ]

        result = generate_weekly_summary(
            "proj_001",
            "2025-11-15",
            [],
            action_items
        )

        # Should identify blocked item as risk
        risk_titles = [r["title"].lower() for r in result["top_risks"]]
        self.assertTrue(any("blocked" in title for title in risk_titles))


class TestCreateReminder(unittest.TestCase):
    """Test reminder creation"""

    def test_create_reminder(self):
        """Test basic reminder creation"""
        action_items = [
            {
                "id": "ai1",
                "title": "Important task",
                "due_date": "2025-11-20T17:00:00Z",
                "owner": "alice"
            }
        ]

        result = create_reminder(
            "ai1",
            "alice@example.com",
            "2 days before",
            action_items
        )

        self.assertNotIn("error", result)
        self.assertIn("reminder_id", result)
        self.assertIn("send_at", result)
        self.assertEqual(result["related_action_item"], "ai1")

    def test_reminder_missing_due_date(self):
        """Test error when action item has no due date"""
        action_items = [
            {"id": "ai1", "title": "No due date", "owner": "alice"}
        ]

        result = create_reminder("ai1", "alice", "1 day before", action_items)

        self.assertIn("error", result)
        self.assertIn("missing due_date", result["message"])

    def test_reminder_invalid_action_id(self):
        """Test error when action item not found"""
        action_items = []

        result = create_reminder("nonexistent", "alice", "1 day before", action_items)

        self.assertIn("error", result)
        self.assertIn("not found", result["message"])


def run_tests():
    """Run all tests and return results"""
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromModule(__import__(__name__))
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    return result


if __name__ == '__main__':
    unittest.main()
