import unittest
from services.semantic_matcher import normalize_skill, classify_skill_match

class TestSemanticMatcher(unittest.TestCase):
    def test_normalization(self):
        self.assertEqual(normalize_skill("JS"), "javascript")
        self.assertEqual(normalize_skill("Postgres"), "postgresql")
        self.assertEqual(normalize_skill("K8s"), "kubernetes")
        self.assertEqual(normalize_skill("Golang"), "go")
        self.assertEqual(normalize_skill("  ReactJS  "), "react")

    def test_exact_match(self):
        candidate_skills = ["Python", "Flask", "Docker"]
        res = classify_skill_match("Python", candidate_skills, "Built microservices in Python.")
        self.assertEqual(res["status"], "exact")
        self.assertEqual(res["score_weight"], 1.0)
        self.assertIn("Python", res["evidence"])

    def test_related_framework_match(self):
        # Candidate has FastAPI, JD requires Flask
        candidate_skills = ["FastAPI", "PostgreSQL", "Docker"]
        resume_text = "Engineered high throughput REST APIs using FastAPI."
        res = classify_skill_match("Flask", candidate_skills, resume_text)
        self.assertEqual(res["status"], "related")
        self.assertEqual(res["score_weight"], 0.65)
        self.assertEqual(res["matched_with"], "FastAPI")

    def test_related_database_match(self):
        # Candidate has PostgreSQL, JD requires MySQL
        candidate_skills = ["PostgreSQL", "React"]
        resume_text = "Designed normalized schema in PostgreSQL database."
        res = classify_skill_match("MySQL", candidate_skills, resume_text)
        self.assertEqual(res["status"], "related")
        self.assertEqual(res["score_weight"], 0.65)

    def test_missing_skill(self):
        candidate_skills = ["HTML", "CSS"]
        resume_text = "Frontend designer with CSS."
        res = classify_skill_match("Kubernetes", candidate_skills, resume_text)
        self.assertEqual(res["status"], "missing")
        self.assertEqual(res["score_weight"], 0.0)

if __name__ == "__main__":
    unittest.main()
