import unittest
from services.optimizer_service import ResumeOptimizerService
from services.comparator_service import JobComparatorService
from services.resume_analyzer import analyze_resume_quality

class TestOptimizerAndFeatures(unittest.TestCase):
    def setUp(self):
        self.optimizer = ResumeOptimizerService()
        self.comparator = JobComparatorService()

    def test_bullet_rewrite(self):
        weak_bullet = "worked on writing backend APIs in Python and fixing bugs"
        res = self.optimizer.optimize_bullet_point(weak_bullet, "Backend Engineer")
        self.assertIn("improved_bullets", res)
        self.assertGreaterEqual(len(res["improved_bullets"]), 2)
        # Check that weak verb "worked on" was replaced with an action verb
        self.assertIn(res.get("action_verb_used", "").lower(), ["engineered", "spearheaded", "developed", "architected"])

    def test_summary_enhancer(self):
        weak_sum = "I am a programmer who knows Python and SQL looking for a job."
        res = self.optimizer.optimize_summary(weak_sum, "Senior Backend Developer", ["Python", "PostgreSQL", "Docker"])
        self.assertIn("optimized_summary", res)
        self.assertIn("Python", res["optimized_summary"])

    def test_ats_quality_analyzer(self):
        sample_resume = """
        Alex Chen
        alex.chen@example.com | (555) 019-2834 | linkedin.com/in/alexchen | github.com/alexchen
        
        Summary
        Experienced software engineer with 5 years building scalable distributed web applications.
        
        Work Experience
        Senior Backend Engineer - CloudTech (2021 - Present)
        • Spearheaded migration of monolith to microservices, reducing p99 latency by 45%.
        • Engineered real-time event pipeline processing 10,000,000 daily messages using Kafka and Python.
        • Deployed automated CI/CD pipelines cut release cycle times by 60%.
        
        Education
        Bachelor of Science in Computer Science - University of California (2020)
        
        Skills
        Languages: Python, JavaScript, TypeScript, Go
        Frameworks: FastAPI, Flask, React, Node.js
        Databases: PostgreSQL, Redis, DynamoDB
        DevOps: Docker, Kubernetes, AWS, Terraform, Git
        
        Projects
        Distributed Task Queue
        • Architected distributed job queue handling 5,000 tasks per second.
        """
        audit = analyze_resume_quality(sample_resume, "pdf")
        self.assertGreaterEqual(audit["ats_score"], 80)
        self.assertEqual(len(audit["sections"]["present"]), 5)
        self.assertTrue(audit["contact_info"]["has_email"])
        self.assertTrue(audit["contact_info"]["has_phone"])
        self.assertTrue(audit["contact_info"]["has_links"])
        self.assertGreater(audit["metrics_found_count"], 3)

    def test_multiple_job_comparison(self):
        resume = "Python software engineer with 4 years building Flask, PostgreSQL, and Docker backend systems."
        jobs = [
            {
                "company": "Company A",
                "title": "Python Backend Engineer",
                "text": "Seeking Python Backend Engineer with strong Flask, PostgreSQL, and Docker skills."
            },
            {
                "company": "Company B",
                "title": "C++ Game Engine Developer",
                "text": "Seeking C++ Graphics Developer with Unreal Engine and DirectX experience."
            }
        ]
        results = self.comparator.compare_multiple_jobs(resume, jobs)
        self.assertEqual(len(results), 2)
        # Company A should rank higher than Company B
        self.assertGreater(results[0]["match_score"], results[1]["match_score"])
        self.assertEqual(results[0]["company_name"], "Company A")

if __name__ == "__main__":
    unittest.main()
