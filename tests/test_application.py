"""SQLite-backed checks for core parsing and application workflows."""
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from sqlalchemy.exc import SQLAlchemyError

os.environ["SECRET_KEY"] = "test-only-secret-that-is-long-enough-123456"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["GEMINI_API_KEY"] = ""
os.environ["PYTHON_DOTENV_DISABLED"] = "1"

from app import create_app, db
from app.services.analysis import compare_skills, extract_experience, extract_qualifications, extract_skills
from app.services.ai import interview_questions, roadmap
from config import Config, DEFAULT_DATABASE_URL, LOCAL_DATABASE_PATH, normalize_database_url, resolve_database_url
from sqlalchemy.engine import make_url
from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateTable


class ConfigurationTests(unittest.TestCase):
    def test_default_database_is_project_instance_sqlite(self):
        url = make_url(DEFAULT_DATABASE_URL)
        self.assertEqual(url.get_backend_name(), "sqlite")
        self.assertEqual(Path(url.database), LOCAL_DATABASE_PATH)
        self.assertEqual(LOCAL_DATABASE_PATH.parts[-2:], ("instance", "placementpilot.db"))

    def test_default_config_validates_and_creates_instance_directory(self):
        original = Config.SQLALCHEMY_DATABASE_URI
        try:
            Config.SQLALCHEMY_DATABASE_URI = DEFAULT_DATABASE_URL
            Config.validate()
            app = create_app()
            self.assertEqual(Path(app.instance_path), LOCAL_DATABASE_PATH.parent)
            self.assertTrue(Path(app.instance_path).is_dir())
        finally:
            Config.SQLALCHEMY_DATABASE_URI = original

    def test_custom_sqlite_url_is_accepted(self):
        original = Config.SQLALCHEMY_DATABASE_URI
        try:
            Config.SQLALCHEMY_DATABASE_URI = "sqlite:///custom.db"
            Config.validate()
        finally:
            Config.SQLALCHEMY_DATABASE_URI = original



    def test_neon_postgres_schemes_normalize_and_keep_ssl_options(self):
        for raw in (
            "postgres://student:private@ep-example-pooler.neon.tech/app?sslmode=require&channel_binding=require",
            "postgresql://student:private@ep-example-pooler.neon.tech/app?sslmode=require&channel_binding=require",
        ):
            parsed = make_url(normalize_database_url(raw))
            self.assertEqual(parsed.drivername, "postgresql+psycopg")
            self.assertEqual(parsed.query["sslmode"], "require")
            self.assertEqual(parsed.query["channel_binding"], "require")
            self.assertEqual(parsed.password, "private")

    def test_existing_psycopg_url_is_preserved_and_validated(self):
        value = "postgresql+psycopg://student:private@ep-example-pooler.neon.tech/app?sslmode=require"
        self.assertEqual(normalize_database_url(value), value)
        original = Config.SQLALCHEMY_DATABASE_URI
        try:
            Config.SQLALCHEMY_DATABASE_URI = value
            Config.validate()
        finally:
            Config.SQLALCHEMY_DATABASE_URI = original

    def test_neon_env_local_is_a_database_url_fallback(self):
        with patch("config.PROCESS_DATABASE_URL", ""), patch.dict(os.environ, {"DATABASE_URL": ""}), patch(
            "config.dotenv_values",
            return_value={"DATABASE_URL": "postgresql://neon-user:private@ep-host-pooler.neon.tech/app?sslmode=require"},
        ):
            parsed = make_url(resolve_database_url())
        self.assertEqual(parsed.drivername, "postgresql+psycopg")
        self.assertEqual(parsed.query["sslmode"], "require")

    def test_local_env_database_url_takes_precedence_over_neon_env_local(self):
        with patch("config.PROCESS_DATABASE_URL", ""), patch.dict(os.environ, {"DATABASE_URL": "sqlite:///instance/placementpilot.db"}), patch(
            "config.dotenv_values",
            return_value={"DATABASE_URL": "postgresql://neon-user:private@ep-host-pooler.neon.tech/app?sslmode=require"},
        ):
            parsed = make_url(resolve_database_url())
        self.assertEqual(parsed.get_backend_name(), "sqlite")

    def test_all_model_tables_compile_with_postgresql_dialect(self):
        from app.models import InterviewPrep, JobAnalysis, LearningRoadmap, SkillProgress, StudentSkill, User
        models = (User, JobAnalysis, StudentSkill, LearningRoadmap, InterviewPrep, SkillProgress)
        for model in models:
            sql = str(CreateTable(model.__table__).compile(dialect=postgresql.dialect()))
            self.assertIn("CREATE TABLE", sql)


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
        self.app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": False, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        if result.exit_code != 0:
            raise AssertionError(result.output)
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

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
        app = create_app({"TESTING": True, "WTF_CSRF_ENABLED": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
        response = app.test_client().post("/logout")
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

    def test_initialization_creates_all_six_tables(self):
        from sqlalchemy import inspect
        result = self.app.test_cli_runner().invoke(args=["init-db"])
        self.assertEqual(result.exit_code, 0, result.output)
        with self.app.app_context():
            names = set(inspect(db.engine).get_table_names())
        self.assertEqual(names, {"user", "job_analysis", "student_skill", "learning_roadmap", "interview_prep", "skill_progress"})

    def test_registration_analysis_roadmap_interview_and_progress(self):
        from app.models import JobAnalysis, SkillProgress
        response = self.client.post("/register", data={"name": "Student One", "email": "one@example.com", "password": "a-long-test-password"})
        self.assertEqual(response.status_code, 302)
        description = "Graduate developer role requiring Python, Flask, SQL and REST API experience. Bachelor's degree preferred. New graduate applicants welcome. " + "Build and maintain reliable software services. " * 3
        response = self.client.post("/analyze", data={"title": "Python Developer", "company": "Example Co", "skills": "Python", "description": description})
        self.assertEqual(response.status_code, 302)
        detail = self.client.get(response.headers["Location"])
        self.assertEqual(detail.status_code, 200)
        self.assertIn(b"Readiness", detail.data)
        with self.app.app_context():
            analysis = db.session.scalar(db.select(JobAnalysis))
            self.assertIsNotNone(analysis)
            self.assertEqual(analysis.readiness_score, 25)
            progress_id = db.session.scalar(db.select(SkillProgress.id).where(SkillProgress.analysis_id == analysis.id))
            analysis_id = analysis.id
        response = self.client.post(f"/analysis/{analysis_id}/roadmap")
        self.assertEqual(response.status_code, 302)
        response = self.client.post(f"/analysis/{analysis_id}/interview")
        self.assertEqual(response.status_code, 302)
        response = self.client.post(f"/progress/{progress_id}", data={"status": "learning"})
        self.assertEqual(response.status_code, 302)
        detail = self.client.get(f"/analysis/{analysis_id}")
        self.assertIn(b"Rule-based", detail.data)
        self.assertIn(b"Learning", detail.data)

    def test_analysis_is_private_to_owning_user(self):
        from app.models import JobAnalysis
        self.client.post("/register", data={"name": "Owner", "email": "owner@example.com", "password": "a-long-test-password"})
        description = "Python role requiring Python and SQL skills. " + "Develop production software for customers. " * 3
        self.client.post("/analyze", data={"title": "Engineer", "skills": "Python", "description": description})
        with self.app.app_context():
            analysis_id = db.session.scalar(db.select(JobAnalysis.id))
        other = self.app.test_client()
        other.post("/register", data={"name": "Other", "email": "other@example.com", "password": "another-long-password"})
        self.assertEqual(other.get(f"/analysis/{analysis_id}").status_code, 404)


if __name__ == "__main__":
    unittest.main()
