"""Offline smoke tests; no Streamlit/Groq API calls are made."""
import json
import os
import tempfile
import unittest
from unittest.mock import patch

# Import workflow without requiring the Groq SDK in this offline test.
import sys
from types import ModuleType
fake_groq = ModuleType("groq")
fake_groq.Groq = object
sys.modules.setdefault("groq", fake_groq)

import workflow
import database


class CareerPilotTests(unittest.TestCase):
    def test_skill_metrics(self):
        data = workflow.calculate_skill_metrics([
            {"skill": "Python", "required_level": 5, "current_level": 2, "priority": "High"},
            {"skill": "Communication", "required_level": 3, "current_level": 3, "priority": "Medium"},
        ])
        self.assertEqual(data["open_gaps"], 1)
        self.assertGreaterEqual(data["readiness_score"], 0)
        self.assertLessEqual(data["readiness_score"], 100)
        self.assertEqual(data["competencies"][0]["gap"], 3)

    def test_skill_rating_parser(self):
        self.assertEqual(workflow.parse_skill_ratings("Python=4, Excel:2"), {"python": 4, "excel": 2})

    def test_quiz_validation(self):
        questions = []
        for i in range(8):
            questions.append({"question": f"Q{i+1}?", "options": {"A": "a", "B": "b", "C": "c", "D": "d"}, "answer": "A", "explanation": "Because."})
        parsed = workflow.parse_quiz(json.dumps({"questions": questions}))
        self.assertEqual(len(parsed["questions"]), 8)
        with self.assertRaises(ValueError):
            workflow.parse_quiz(json.dumps({"questions": questions[:7]}))

    def test_database_account_and_profile(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "test.db")
            with patch.object(database, "DB_PATH", path):
                database.init_db()
                user = database.create_user("demo@example.com", "Demo User", "long-password-123")
                self.assertIsNotNone(database.authenticate("DEMO@example.com", "long-password-123"))
                self.assertIsNone(database.authenticate("demo@example.com", "wrong-password"))
                profile = {"career_goal": "Data Analyst"}
                database.save_profile(user["id"], profile)
                self.assertEqual(database.load_profile(user["id"]), profile)
                saved_run = {"success": True, "completed": {"stage": "report"}}
                database.save_workflow(user["id"], saved_run)
                self.assertEqual(database.load_latest_workflow(user["id"]), saved_run)
                database.save_assessment(user["id"], "Quiz", "score", 6, 8)
                self.assertEqual(database.dashboard_stats(user["id"])["assessments"], 1)


if __name__ == "__main__":
    unittest.main()
