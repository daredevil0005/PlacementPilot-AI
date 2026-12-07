"""Database-independent checks for core parsing and public/auth page behavior.

End-to-end data workflows require the separately configured MySQL database.
"""
import os
import unittest
from unittest.mock import MagicMock, patch
from sqlalchemy.exc import SQLAlchemyError

os.environ.setdefault("SECRET_KEY", "test-only-secret-that-is-long-enough-123456")
os.environ.setdefault("DATABASE_URL", "mysql+pymysql://test:test@127.0.0.1:3306/test_db")

from app import create_app
from app.services.analysis import compare_skills, extract_experience, extract_qualifications, extract_skills
from app.services.ai import interview_questions, roadmap


class AnalysisLogicTests(unittest.TestCase):
    def test_extracts_supported_skills_qualifications_and_experience(self):
        text = "B.Tech degree. Seeking Python, SQL and React. Requires 2+ years experience."
        self.assertEqual(extract_skills(text), ["Python", "React", "SQL"])
        self.assertIn("B.Tech", extract_qualifications(text)[0])
        self.assertEqual(extract_experience(text), "2+ years")

    def test_readiness_is_transparent_and_case_insensitive(self):
        matched, missing, score = compare_skills(["Python", "SQL", "React"], ["python", "SQL"])
        self.assertEqual(matched, ["Python", "SQL"])
        self.assertEqual(missing, ["React"])
        self.assertEqual(score, 67)
        self.assertEqual(compare_skills([], ["Python"])[2], 0)

    def test_fallbacks_are_available_and_labeled(self):
        app = create_app({"TESTING": True, "GEMINI_API_KEY": ""})
        with app.app_context():
            items, source = roadmap("Developer", ["Python"])
            self.assertEqual(source, "rules")
            self.assertEqual(items[0]["skill"], "Python")
            questions, source = interview_questions("Developer", "Python role", ["Python"])
            self.assertEqual(source, "rules")
            self.assertTrue(questions[0]["question"])


class WebSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": True})
        self.client = self.app.test_client()

    def test_public_and_auth_pages_render(self):
        for path in ("/", "/register", "/login"):
            response = self.client.get(path)
            self.assertEqual(response.status_code, 200, path)
            self.assertIn(b"PlacementPilot", response.data)

    def test_private_dashboard_requires_authentication(self):
        response = self.client.get("/dashboard")
        self.assertEqual(response.status_code, 302)
        self.assertIn(b"/login", response.data)

    def test_csrf_rejects_a_post_without_token(self):
        response = self.client.post("/logout")
        self.assertEqual(response.status_code, 400)

    def test_health_check_reports_database_readiness(self):
        connection = MagicMock()
        connection.__enter__.return_value = connection
        with self.app.app_context():
            with patch("app.db.engine.connect", return_value=connection):
                response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json, {"status": "ok", "database": "ok"})

    def test_health_check_reports_unavailable_database(self):
        with self.app.app_context():
            with patch("app.db.engine.connect", side_effect=SQLAlchemyError("database down")):
                response = self.client.get("/healthz")
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()
