from .matcher import ResumeMatcherService

class JobComparatorService:
    def __init__(self):
        self.matcher = ResumeMatcherService()

    def compare_multiple_jobs(self, resume_text: str, job_descriptions: list) -> list:
        """
        Compare a single candidate resume against multiple target job descriptions.
        Returns a sorted list of comparisons (highest match score first).
        """
        if not resume_text:
            raise ValueError("Resume text is required for comparison.")
        if not job_descriptions or not isinstance(job_descriptions, list):
            raise ValueError("A list of job descriptions is required.")

        results = []
        for idx, jd_item in enumerate(job_descriptions[:6]):  # Max 6 jobs per comparison
            if isinstance(jd_item, str):
                jd_text = jd_item
                company = f"Company {idx + 1}"
                title = f"Role {idx + 1}"
            elif isinstance(jd_item, dict):
                jd_text = jd_item.get("text") or jd_item.get("raw_text") or ""
                company = jd_item.get("company") or jd_item.get("company_name") or f"Company {idx + 1}"
                title = jd_item.get("title") or jd_item.get("job_title") or f"Role {idx + 1}"
            else:
                continue

            if not jd_text.strip():
                continue

            try:
                analysis = self.matcher.analyze_match(resume_text, jd_text)
                company_resolved = company if company and company != "Target Company" else (analysis.get("company_name") or "Target Company")
                title_resolved = title if title and title != "Target Role" else (analysis.get("job_title") or "Target Role")
                results.append({
                    "job_index": idx,
                    "company_name": company_resolved,
                    "job_title": title_resolved,
                    "match_score": analysis.get("match_score", 0),
                    "breakdown_scores": analysis.get("breakdown_scores", {}),
                    "matched_skills": analysis.get("matched_skills", []),
                    "missing_skills": analysis.get("missing_skills", []),
                    "related_skills": analysis.get("related_skills", []),
                    "summary": analysis.get("summary", ""),
                    "raw_text": jd_text[:200] + "..."
                })
            except Exception as e:
                print(f"[Comparator] Error matching JD #{idx}: {e}")
                results.append({
                    "job_index": idx,
                    "company_name": company,
                    "job_title": title,
                    "match_score": 0,
                    "matched_skills": [],
                    "missing_skills": ["Unable to evaluate"],
                    "summary": "Could not evaluate this job description right now.",
                    "raw_text": jd_text[:200]
                })

        # Sort descending by match_score
        results.sort(key=lambda x: x["match_score"], reverse=True)
        return results
