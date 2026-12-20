"""Offline regression tests. Run from the repository root with unittest test_roadmap."""

import json
import unittest
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import roadmap_report as report
import workflow as wf


def student(**changes):
    fields = dict(
        name="Demo",
        education="BSc",
        experience="Student / Fresher",
        province="Islamabad",
        career_goal="Systems research internship",
        target_sector=wf.RESEARCH_SECTOR,
        government_exam="Not Applicable",
        skills="C++",
        weak_areas="Benchmarking",
        study_hours=3,
        days=30,
    )
    return wf.UserProfile(**{**fields, **changes})


def response(prompt, json_mode=False):
    if not json_mode:
        return "Test feedback"
    if "STAGE: ASSESSMENT" in prompt:
        return json.dumps(
            {
                "questions": [
                    {
                        "question": "Which is a time unit?",
                        "options": {"A": "ms", "B": "kg"},
                        "answer": "A",
                    }
                ]
            }
        )
    schedule = json.loads(prompt.split("in order:\n")[1].splitlines()[0])
    return json.dumps(
        {
            "phases": [
                dict(
                    phase=slot["phase"],
                    goal="Study timers",
                    task="Run a C++ benchmark",
                    milestone="Compare two runs",
                    resource_type="Technical manual",
                    max_hours=9999,
                    end_day=1000,
                )
                for slot in schedule
            ],
            "portfolio": "Reproducible timing report",
            "deferred": "Second platform",
        }
    )


class RoadmapTests(unittest.TestCase):
    def test_all_slider_budgets(self):
        for days in range(7, 181):
            for hours in range(1, 13):
                slots = wf.roadmap_schedule(days, hours)
                self.assertLessEqual(len(slots), 8)
                start = 1
                for i, slot in enumerate(slots, 1):
                    self.assertEqual((slot["phase"], slot["start_day"]), (i, start))
                    self.assertGreaterEqual(slot["end_day"], start)
                    self.assertEqual(slot["max_hours"], (slot["end_day"] - start + 1) * hours)
                    minutes = [slot[k] for k in ("learn_min", "practice_min", "review_min")]
                    self.assertTrue(all(x > 0 and x % 15 == 0 for x in minutes))
                    self.assertEqual(sum(minutes), 60 * slot["max_hours"])
                    start = slot["end_day"] + 1
                self.assertEqual(start, days + 1)
                self.assertEqual(sum(s["max_hours"] for s in slots), days * hours)

    def test_invalid_budget(self):
        for args in ((0, 1), (7, -1)):
            with self.assertRaises(ValueError):
                wf.roadmap_schedule(*args)

    @patch("workflow.call_ai", side_effect=response)
    def test_structured_reports(self, ai):
        profile = student(career_goal="R&D <script>alert(1)</script>", days=180)
        result = wf.run_full_workflow(profile)
        self.assertTrue(result["success"])
        data = result["roadmap_data"]
        self.assertEqual(data["phases"][-1]["end_day"], 180)
        self.assertEqual(data["phases"][-1]["max_hours"], 78)
        self.assertIn("Benchmarking", ai.call_args_list[2].args[0])
        self.assertIn("lab alignment", ai.call_args_list[2].args[0])
        data["phases"][0]["task"] = "<img src=x onerror=alert(1)>"
        html = report.build_html(data, profile).decode()
        self.assertNotIn("<script>", html)
        self.assertNotIn("<img", html)
        self.assertIn("&lt;img", html)
        self.assertEqual(html.count('class="cp-phase"'), 8)
        pdf = report.build_pdf(data, profile)
        self.assertTrue(pdf.startswith(b"%PDF-") and pdf.rstrip().endswith(b"%%EOF"))

    def test_retry_and_fallback(self):
        profile = student(days=7)
        bad = '{"phases":[{"phase":true}]}'
        with patch("workflow.call_ai", side_effect=[bad, "{}", "Review your work."]):
            context = {}
            text = wf.stage_roadmap(profile, context)
        self.assertIn("21 h max", text)
        self.assertIn("Review your work.", text)
        self.assertNotIn("roadmap_data", context)
        with patch(
            "workflow.call_ai", side_effect=["invalid", response('in order:\n[{"phase":1}]', True)]
        ):
            wf.stage_roadmap(profile, context)
        self.assertEqual(context["roadmap_data"]["days"], 7)

    def test_error_privacy(self):
        with patch("workflow.call_ai", side_effect=RuntimeError("private provider message")):
            result = wf.run_full_workflow(student())
        self.assertFalse(result["success"])
        self.assertNotIn("private provider message", str(result))

    @patch("workflow.call_ai", side_effect=response)
    def test_urdu(self, ai):
        profile = student(language="Urdu", career_goal="تحقیق")
        data = wf.run_full_workflow(profile)["roadmap_data"]
        html = report.build_html(data, profile).decode()
        self.assertIn('dir="rtl"', html)
        self.assertIn("تحقیق", html)

    def run_app(self, goal, choices=None, downloads=8):
        app = AppTest.from_file("App.py", default_timeout=15).run()
        app.text_input[0].set_value("Example student")
        app.text_input[2].set_value(goal)
        app.text_area[0].set_value("C++")
        app.text_area[1].set_value("Benchmarking")
        for select in app.selectbox:
            if select.label in (choices or {}):
                select.select(choices[select.label])
        app.button[0].click().run()
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        self.assertEqual(len(app.tabs), 6)
        self.assertTrue(app.session_state["result"]["success"])
        self.assertEqual(len(app.get("download_button")), downloads)
        return app

    @patch("workflow.call_ai", side_effect=response)
    def test_research_app_quiz_interview(self, ai):
        app = self.run_app("Research internship")
        self.assertEqual(app.session_state["profile"].target_sector, wf.RESEARCH_SECTOR)
        self.assertIn("Research applications", app.tabs[3].label)
        self.assertIn("Explore papers", [x.label for x in app.get("link_button")])
        app.button[1].click().run()
        self.assertIn("1/1", app.session_state["quiz_review"])
        app.text_area[-2].set_value("Why this lab?")
        app.text_area[-1].set_value("I study embedded systems.")
        app.button[2].click().run()
        self.assertFalse(app.exception)
        self.assertEqual(app.session_state["interview_review"], "Test feedback")

    @patch("workflow.call_ai", side_effect=response)
    def test_private_job_app(self, ai):
        app = self.run_app("Embedded engineer")
        self.assertIn("Pakistan JobMate", app.tabs[3].label)
        self.assertTrue(any("LinkedIn Jobs" in x.label for x in app.get("link_button")))

    @patch("workflow.call_ai", side_effect=response)
    def test_government_exam(self, ai):
        app = self.run_app(
            "CSS Officer",
            {"Preferred Sector": "Government Sector", "Government Job / Exam Target": "FPSC / CSS"},
        )
        labels = [x.label for x in app.get("link_button")]
        self.assertTrue(any("FPSC / CSS" in label for label in labels))
        self.assertIn("STAGE: PAKISTAN JOBMATE", ai.call_args_list[3].args[0])

    @patch("workflow.call_ai", side_effect=response)
    def test_urdu_app(self, ai):
        app = self.run_app("Research fellowship", {"AI Response Language": "Urdu"}, downloads=7)
        self.assertIn("Download formatted HTML", [x.label for x in app.get("download_button")])
        self.assertTrue(any("Save as PDF" in c.value for c in app.caption))

    def test_invalid_roadmap_keeps_later_stages(self):
        def malformed(prompt, json_mode=False):
            if json_mode and "STAGE: LEARNING ROADMAP" in prompt:
                return "{}"
            return response(prompt, json_mode)

        with patch("workflow.call_ai", side_effect=malformed):
            app = self.run_app("Embedded engineer", downloads=6)
        self.assertIsNone(app.session_state["result"]["roadmap_data"])
        self.assertIn("Text guidance", app.session_state["result"]["completed"][wf.ROADMAP_STAGE])
