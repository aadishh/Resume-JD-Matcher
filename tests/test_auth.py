import unittest
import os
from config import Config
from services.auth_service import (
    hash_password, verify_password, generate_auth_token, decode_auth_token
)
from models.database import init_db
from models.repositories import UserRepository, ResumeRepository

class TestAuthAndIsolation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Point to isolated test database
        cls._orig_db_path = Config.DATABASE_PATH
        cls._orig_db_url = Config.DATABASE_URL
        Config.DATABASE_PATH = "test_auth_suite.db"
        Config.DATABASE_URL = "sqlite:///test_auth_suite.db"
        init_db()

    @classmethod
    def tearDownClass(cls):
        Config.DATABASE_PATH = cls._orig_db_path
        Config.DATABASE_URL = cls._orig_db_url
        if os.path.exists("test_auth_suite.db"):
            os.remove("test_auth_suite.db")

    def test_password_hashing(self):
        plain = "SuperSecretPassword123"
        hashed = hash_password(plain)
        self.assertNotEqual(plain, hashed)
        self.assertTrue(verify_password(plain, hashed))
        self.assertFalse(verify_password("WrongPassword", hashed))

    def test_token_lifecycle_and_tampering(self):
        user_id = "test-user-uuid-1234"
        token = generate_auth_token(user_id)
        self.assertIsInstance(token, str)

        decoded = decode_auth_token(token)
        self.assertEqual(decoded, user_id)

        # Tampered token
        tampered = token[:-4] + "abcd"
        self.assertIsNone(decode_auth_token(tampered))

    def test_multi_tenant_user_isolation(self):
        # Create User A
        user_a = UserRepository.create_user("user_a@example.com", "hash1", "User A", "Backend")
        # Create User B
        user_b = UserRepository.create_user("user_b@example.com", "hash2", "User B", "Frontend")

        # Save resume for User A
        res_a = ResumeRepository.create_resume(
            user_id=user_a["id"],
            filename="user_a_resume.pdf",
            file_type="pdf",
            raw_text="User A confidential resume text"
        )

        # User A can read their own resume
        fetched_by_a = ResumeRepository.get_by_id(res_a["id"], user_a["id"])
        self.assertIsNotNone(fetched_by_a)
        self.assertEqual(fetched_by_a["filename"], "user_a_resume.pdf")

        # User B CANNOT read User A's resume (Strict Data Isolation)
        fetched_by_b = ResumeRepository.get_by_id(res_a["id"], user_b["id"])
        self.assertIsNone(fetched_by_b)

        # User B's list should not include User A's resume
        b_resumes = ResumeRepository.get_all_for_user(user_b["id"])
        self.assertEqual(len(b_resumes), 0)

if __name__ == "__main__":
    unittest.main()
