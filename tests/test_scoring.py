import unittest
from services.scoring_engine import calculate_deterministic_score

class TestScoringEngine(unittest.TestCase):
    def test_perfect_score(self):
        skills = [
            {"score_weight": 1.0},
            {"score_weight": 1.0},
            {"score_weight": 1.0}
        ]
        exp = {"years_required": 3, "years_found": 5, "seniority_matched": True}
        edu = {"matched": True, "level_required": "BS", "level_found": "BS"}
        domain = {"relevant_projects_count": 3, "domain_match": True}

        res = calculate_deterministic_score(skills, exp, edu, domain)
        self.assertEqual(res["overall_score"], 100)
        self.assertEqual(res["breakdown"]["skills_score"], 100)
        self.assertEqual(res["breakdown"]["experience_score"], 100)
        self.assertEqual(res["breakdown"]["education_score"], 100)
        self.assertEqual(res["breakdown"]["domain_score"], 100)

    def test_zero_skills_score(self):
        skills = [
            {"score_weight": 0.0},
            {"score_weight": 0.0}
        ]
        exp = {"years_required": 5, "years_found": 0, "seniority_matched": False}
        edu = {"matched": False, "level_required": "BS", "level_found": None}
        domain = {"relevant_projects_count": 0, "domain_match": False}

        res = calculate_deterministic_score(skills, exp, edu, domain)
        self.assertTrue(0 <= res["overall_score"] <= 30)
        self.assertEqual(res["breakdown"]["skills_score"], 0)

    def test_partial_semantic_skills_score(self):
        skills = [
            {"score_weight": 1.0},   # Exact
            {"score_weight": 0.65},  # Related (e.g. FastAPI for Flask)
            {"score_weight": 0.40},  # Transferable
            {"score_weight": 0.0}    # Missing
        ]
        exp = {"years_required": 3, "years_found": 2, "seniority_matched": True}
        edu = {"matched": True, "level_required": "BS", "level_found": "BS"}
        domain = {"relevant_projects_count": 2, "domain_match": True}

        res = calculate_deterministic_score(skills, exp, edu, domain)
        self.assertTrue(50 <= res["overall_score"] <= 85)
        # Average weight = (1.0 + 0.65 + 0.40 + 0.0) / 4 = 0.5125 -> ~51%
        self.assertEqual(res["breakdown"]["skills_score"], 51)

    def test_bounds_guarantee(self):
        # Even with extreme inputs, score must stay within [0, 100]
        res = calculate_deterministic_score([], {}, {}, {})
        self.assertTrue(0 <= res["overall_score"] <= 100)

if __name__ == "__main__":
    unittest.main()
