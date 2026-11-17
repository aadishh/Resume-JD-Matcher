import json
from .gemini_service import GeminiService
from .semantic_matcher import classify_skill_match
from .scoring_engine import calculate_deterministic_score
from .resume_analyzer import analyze_resume_quality
from .roadmap_service import RoadmapService

class ResumeMatcherService:
    def __init__(self):
        self.gemini = GeminiService()
        self.roadmap_service = RoadmapService()

    def analyze_match(self, resume_text: str, job_description: str) -> dict:
        """
        Analyze a candidate's resume against a target job description.
        Combines AI structured fact extraction, semantic skill taxonomy matching,
        and deterministic mathematical scoring.
        """
        if not resume_text or not job_description:
            raise ValueError("Both resume text and job description are required.")

        # 1. Structured entity extraction via Gemini (with heuristic fallback)
        resume_facts = self.gemini.extract_resume_facts(resume_text)
        jd_facts = self.gemini.extract_job_requirements(job_description)

        cand_skills = resume_facts.get("technical_skills", [])
        req_skills = jd_facts.get("required_skills", [])

        # 2. Semantic Skill Classification & Evidence Gathering
        classifications = []
        for req in req_skills:
            item = classify_skill_match(req, cand_skills, resume_text)
            classifications.append(item)

        exact_matches = [c for c in classifications if c["status"] == "exact"]
        related_matches = [c for c in classifications if c["status"] == "related"]
        transferable_matches = [c for c in classifications if c["status"] == "transferable"]
        missing_skills = [c for c in classifications if c["status"] == "missing"]

        # 3. Alignments for Experience, Education, and Projects
        cand_years = resume_facts.get("estimated_total_years_experience", 2)
        req_years = jd_facts.get("required_years_experience", 2)
        exp_alignment = {
            "years_required": req_years,
            "years_found": cand_years,
            "seniority_matched": cand_years >= req_years
        }

        cand_edu = resume_facts.get("education", [])
        has_edu = len(cand_edu) > 0
        edu_alignment = {
            "matched": has_edu,
            "level_required": jd_facts.get("required_education", "Degree in CS or related"),
            "level_found": cand_edu[0].get("degree", "Degree") if cand_edu else "Not specified"
        }

        cand_projects = resume_facts.get("projects", [])
        domain_alignment = {
            "relevant_projects_count": len(cand_projects),
            "domain_match": True if len(cand_skills) >= 3 else False
        }

        # 4. Deterministic Scoring Engine
        scoring_result = calculate_deterministic_score(
            classifications, exp_alignment, edu_alignment, domain_alignment
        )
        overall_score = scoring_result["overall_score"]

        # 5. Summary and Recommendations
        ai_recommendation = self.gemini.generate_recommendations_and_summary(
            resume_summary=resume_facts.get("overall_summary", ""),
            jd_summary=f"{jd_facts.get('job_title', 'Role')} at {jd_facts.get('company_name', 'Company')}",
            matched=[c["required_skill"] for c in exact_matches + related_matches],
            missing=[c["required_skill"] for c in missing_skills],
            score=overall_score
        )

        # 6. Build Learning Roadmap for Missing Skills
        roadmap_items = self.roadmap_service.generate_roadmap_for_gaps(
            missing_skills=[c["required_skill"] for c in missing_skills],
            target_role=jd_facts.get("job_title", "Software Engineer")
        )

        # 7. Resume Quality Audit
        ats_audit = analyze_resume_quality(resume_text)

        # Structured Backward-Compatible & Enterprise Payload
        return {
            # Backward-compatible fields
            "match_score": overall_score,
            "matched_skills": [c["required_skill"] for c in exact_matches],
            "missing_skills": [c["required_skill"] for c in missing_skills],
            "summary": ai_recommendation.get("eligibility_summary", ""),
            "recommendations": ai_recommendation.get("priority_improvements", []),
            
            # Enterprise Intelligence Platform additions
            "job_title": jd_facts.get("job_title", "Target Role"),
            "company_name": jd_facts.get("company_name", "Target Company"),
            "breakdown_scores": scoring_result["breakdown"],
            "scoring_weights": scoring_result["weights"],
            "formula_explanation": scoring_result["formula_explanation"],
            "detailed_explanation": ai_recommendation.get("detailed_explanation", ""),
            "key_strengths": ai_recommendation.get("key_strengths", []),
            "related_skills": [
                {
                    "required_skill": c["required_skill"],
                    "candidate_skill": c["matched_with"],
                    "explanation": c["explanation"]
                }
                for c in related_matches + transferable_matches
            ],
            "matched_skills_with_evidence": classifications,
            "learning_roadmap": roadmap_items,
            "ats_compatibility": ats_audit,
            "candidate_facts": resume_facts
        }
