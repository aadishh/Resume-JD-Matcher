import os
import sys
import types
import unittest
from unittest.mock import MagicMock, patch

from config import Config
from models.database import _adapt_placeholders, _get_postgres_url, get_db_connection, init_db, is_postgres
from models.repositories import (
    AnalysisRepository,
    JobRepository,
    ResumeRepository,
    RoadmapRepository,
    UserRepository,
)


class TestDatabaseConfigAndPostgresAdapter(unittest.TestCase):
    def setUp(self):
        self._orig_url = Config.DATABASE_URL
        self._orig_path = Config.DATABASE_PATH

    def tearDown(self):
        Config.DATABASE_URL = self._orig_url
        Config.DATABASE_PATH = self._orig_path

    def test_sqlite_default_not_postgres(self):
        Config.DATABASE_URL = "sqlite:///careermatch.db"
        self.assertFalse(is_postgres())
        self.assertEqual(_get_postgres_url(), "")

        Config.DATABASE_URL = ""
        self.assertFalse(is_postgres())

    def test_postgres_url_normalization_and_neon_ssl(self):
        Config.DATABASE_URL = "postgres://user:pass@ep-demo.us-east-2.aws.neon.tech/neondb"
        self.assertTrue(is_postgres())
        self.assertEqual(
            _get_postgres_url(),
            "postgresql://user:pass@ep-demo.us-east-2.aws.neon.tech/neondb?sslmode=require",
        )

        Config.DATABASE_URL = "postgresql://user:pass@ep-demo.neon.tech/careermatch?sslmode=verify-full"
        self.assertEqual(
            _get_postgres_url(),
            "postgresql://user:pass@ep-demo.neon.tech/careermatch?sslmode=verify-full",
        )

    def test_adapt_placeholders_preserves_string_literals(self):
        sql = "SELECT * FROM users WHERE email = ? AND note = 'what?' AND x = 'it''s?' AND id = ?"
        self.assertEqual(
            _adapt_placeholders(sql),
            "SELECT * FROM users WHERE email = %s AND note = 'what?' AND x = 'it''s?' AND id = %s",
        )

    def test_postgres_connection_and_init_db_mocked(self):
        Config.DATABASE_URL = "postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require"

        mock_cursor = MagicMock()
        mock_cursor.fetchone.return_value = {"count": 2}
        mock_raw_conn = MagicMock()
        mock_raw_conn.cursor.return_value = mock_cursor

        fake_psycopg2 = types.ModuleType("psycopg2")
        fake_psycopg2.connect = MagicMock(return_value=mock_raw_conn)
        fake_extras = types.ModuleType("psycopg2.extras")
        fake_extras.RealDictCursor = object()
        fake_psycopg2.extras = fake_extras

        with patch.dict(sys.modules, {"psycopg2": fake_psycopg2, "psycopg2.extras": fake_extras}):
            init_db()

            fake_psycopg2.connect.assert_called_once_with(
                "postgresql://user:pass@ep-demo.neon.tech/neondb?sslmode=require",
                connect_timeout=15,
            )
            executed_sqls = [call.args[0] for call in mock_cursor.execute.call_args_list]
            self.assertIn("SELECT pg_advisory_xact_lock(%s);", executed_sqls)
            self.assertTrue(any("CREATE TABLE IF NOT EXISTS users" in s for s in executed_sqls))
            self.assertTrue(any("CREATE TABLE IF NOT EXISTS saved_jobs" in s for s in executed_sqls))
            mock_raw_conn.commit.assert_called_once()
            mock_raw_conn.close.assert_called_once()

            conn = get_db_connection()
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) AS count FROM users WHERE id = ?", ("u1",))
            mock_cursor.execute.assert_called_with("SELECT COUNT(*) AS count FROM users WHERE id = %s", ("u1",))
            self.assertEqual(cur.fetchone()["count"], 2)


class TestRepositoryPersistenceAndFKs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._orig_path = Config.DATABASE_PATH
        cls._orig_url = Config.DATABASE_URL
        Config.DATABASE_PATH = "test_db_suite.db"
        Config.DATABASE_URL = "sqlite:///test_db_suite.db"
        init_db()

    @classmethod
    def tearDownClass(cls):
        Config.DATABASE_PATH = cls._orig_path
        Config.DATABASE_URL = cls._orig_url
        if os.path.exists("test_db_suite.db"):
            os.remove("test_db_suite.db")

    def test_resume_versions_and_skill_gaps_roundtrip(self):
        user = UserRepository.create_user("dbtest@example.com", "hash", "DB Test", "Backend")
        resume = ResumeRepository.create_resume(user["id"], "cv.pdf", "pdf", "Python Flask SQL")
        v1 = ResumeRepository.save_version(resume["id"], user["id"], "Optimized CV v1", "Initial")
        v2 = ResumeRepository.save_version(resume["id"], user["id"], "Optimized CV v2", "Second")
        self.assertEqual(v1["version_num"], 1)
        self.assertEqual(v2["version_num"], 2)

        job = JobRepository.create_job(user["id"], "Backend Engineer", "Acme", "Python PostgreSQL")
        analysis = AnalysisRepository.create_analysis(
            user_id=user["id"],
            resume_id=resume["id"],
            job_id=job["id"],
            overall_score=82,
            breakdown_scores={"skills": 85},
            matched_skills=["Python"],
            missing_skills=["Kubernetes"],
            related_skills=[],
            eligibility_summary="Strong match",
            detailed_explanation="Matches core backend skills.",
        )

        gap_ids = RoadmapRepository.create_skill_gaps(
            analysis["id"],
            user["id"],
            [{"skill_name": "Kubernetes", "priority": "High", "why_it_matters": "Container orchestration"}],
        )
        self.assertEqual(len(gap_ids), 1)

        gaps = RoadmapRepository.get_by_user(user["id"])
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0]["analysis_id"], analysis["id"])
        self.assertEqual(gaps[0]["user_id"], user["id"])
        self.assertEqual(RoadmapRepository.toggle_completed(gap_ids[0], user["id"]), 1)


if __name__ == "__main__":
    unittest.main()
