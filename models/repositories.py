import uuid
import json
from datetime import datetime
from .database import get_db_connection

class UserRepository:
    @staticmethod
    def create_user(email: str, password_hash: str, full_name: str, target_role: str = "") -> dict:
        user_id = str(uuid.uuid4())
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO users (id, email, password_hash, full_name, target_role)
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, email.lower().strip(), password_hash, full_name.strip(), target_role.strip())
        )
        conn.commit()
        conn.close()
        return UserRepository.get_by_id(user_id)

    @staticmethod
    def get_by_email(email: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def get_by_id(user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, email, full_name, target_role, created_at FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None

    @staticmethod
    def update_profile(user_id: str, full_name: str, target_role: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE users SET full_name = ?, target_role = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ?""",
            (full_name.strip(), target_role.strip(), user_id)
        )
        conn.commit()
        conn.close()
        return UserRepository.get_by_id(user_id)


class ResumeRepository:
    @staticmethod
    def create_resume(user_id: str, filename: str, file_type: str, raw_text: str,
                      quality_score: int = 0, ats_score: int = 0, parsed_data: dict = None) -> dict:
        resume_id = str(uuid.uuid4())
        parsed_json = json.dumps(parsed_data or {})
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO resumes (id, user_id, filename, file_type, raw_text, quality_score, ats_score, parsed_data)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (resume_id, user_id, filename, file_type, raw_text, quality_score, ats_score, parsed_json)
        )
        conn.commit()
        conn.close()
        return ResumeRepository.get_by_id(resume_id, user_id)

    @staticmethod
    def get_by_id(resume_id: str, user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        data = dict(row)
        try:
            data["parsed_data"] = json.loads(data["parsed_data"])
        except Exception:
            data["parsed_data"] = {}
        return data

    @staticmethod
    def get_all_for_user(user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, filename, file_type, quality_score, ats_score, created_at, updated_at FROM resumes WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def update_scores(resume_id: str, user_id: str, quality_score: int, ats_score: int, parsed_data: dict):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """UPDATE resumes SET quality_score = ?, ats_score = ?, parsed_data = ?, updated_at = CURRENT_TIMESTAMP
               WHERE id = ? AND user_id = ?""",
            (quality_score, ats_score, json.dumps(parsed_data), resume_id, user_id)
        )
        conn.commit()
        conn.close()

    @staticmethod
    def delete_resume(resume_id: str, user_id: str) -> bool:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM resumes WHERE id = ? AND user_id = ?", (resume_id, user_id))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted

    @staticmethod
    def save_version(resume_id: str, user_id: str, optimized_text: str, changelog: str = "") -> dict:
        version_id = str(uuid.uuid4())
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) AS count FROM resume_versions WHERE resume_id = ?", (resume_id,))
        count = cursor.fetchone()["count"]
        version_num = count + 1
        cursor.execute(
            """INSERT INTO resume_versions (id, resume_id, user_id, version_num, optimized_text, changelog)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (version_id, resume_id, user_id, version_num, optimized_text, changelog)
        )
        conn.commit()
        conn.close()
        return {"id": version_id, "version_num": version_num, "changelog": changelog}

    @staticmethod
    def get_versions(resume_id: str, user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM resume_versions WHERE resume_id = ? AND user_id = ? ORDER BY version_num DESC",
            (resume_id, user_id)
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]


class JobRepository:
    @staticmethod
    def create_job(user_id: str, job_title: str, company_name: str, raw_text: str, extracted_skills: list = None) -> dict:
        job_id = str(uuid.uuid4())
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO job_descriptions (id, user_id, company_name, job_title, raw_text, extracted_skills)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (job_id, user_id, company_name, job_title, raw_text, json.dumps(extracted_skills or []))
        )
        conn.commit()
        conn.close()
        return JobRepository.get_by_id(job_id, user_id)

    @staticmethod
    def get_by_id(job_id: str, user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM job_descriptions WHERE id = ? AND user_id = ?", (job_id, user_id))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        data = dict(row)
        try:
            data["extracted_skills"] = json.loads(data["extracted_skills"])
        except Exception:
            data["extracted_skills"] = []
        return data

    @staticmethod
    def get_all_for_user(user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, company_name, job_title, created_at FROM job_descriptions WHERE user_id = ? ORDER BY created_at DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]


class AnalysisRepository:
    @staticmethod
    def create_analysis(user_id: str, resume_id: str, job_id: str, overall_score: int,
                        breakdown_scores: dict, matched_skills: list, missing_skills: list,
                        related_skills: list, eligibility_summary: str, detailed_explanation: str) -> dict:
        analysis_id = str(uuid.uuid4())
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            """INSERT INTO match_analyses 
               (id, user_id, resume_id, job_id, overall_score, breakdown_scores, 
                matched_skills, missing_skills, related_skills, eligibility_summary, detailed_explanation)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (analysis_id, user_id, resume_id, job_id, overall_score,
             json.dumps(breakdown_scores), json.dumps(matched_skills), json.dumps(missing_skills),
             json.dumps(related_skills), eligibility_summary, detailed_explanation)
        )
        conn.commit()
        conn.close()
        return AnalysisRepository.get_by_id(analysis_id, user_id)

    @staticmethod
    def get_by_id(analysis_id: str, user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.*, r.filename as resume_filename, j.job_title, j.company_name
            FROM match_analyses a
            LEFT JOIN resumes r ON a.resume_id = r.id
            LEFT JOIN job_descriptions j ON a.job_id = j.id
            WHERE a.id = ? AND a.user_id = ?
        """, (analysis_id, user_id))
        row = cursor.fetchone()
        conn.close()
        if not row:
            return None
        data = dict(row)
        for key in ["breakdown_scores", "matched_skills", "missing_skills", "related_skills"]:
            try:
                data[key] = json.loads(data[key])
            except Exception:
                data[key] = {} if key == "breakdown_scores" else []
        return data

    @staticmethod
    def get_history_for_user(user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT a.id, a.overall_score, a.eligibility_summary, a.created_at,
                   r.filename as resume_filename,
                   COALESCE(j.job_title, 'Target Job') as job_title,
                   COALESCE(j.company_name, 'Company') as company_name
            FROM match_analyses a
            LEFT JOIN resumes r ON a.resume_id = r.id
            LEFT JOIN job_descriptions j ON a.job_id = j.id
            WHERE a.user_id = ?
            ORDER BY a.created_at DESC
        """, (user_id,))
        rows = cursor.fetchall()
        conn.close()
        return [dict(r) for r in rows]

    @staticmethod
    def delete_analysis(analysis_id: str, user_id: str) -> bool:
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM match_analyses WHERE id = ? AND user_id = ?", (analysis_id, user_id))
        deleted = cursor.rowcount > 0
        conn.commit()
        conn.close()
        return deleted


class RoadmapRepository:
    @staticmethod
    def create_skill_gaps(analysis_id: str, user_id: str, gaps: list) -> list:
        conn = get_db_connection()
        cursor = conn.cursor()
        saved_gaps = []
        for gap in gaps:
            gap_id = str(uuid.uuid4())
            cursor.execute(
                """INSERT INTO skill_gaps 
                   (id, analysis_id, user_id, skill_name, priority, why_it_matters, free_resources, practical_project_ideas, completed)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, 0)""",
                (gap_id, analysis_id, user_id, gap.get("skill_name", "Skill"),
                 gap.get("priority", "Medium"), gap.get("why_it_matters", ""),
                 json.dumps(gap.get("free_resources", [])),
                 json.dumps(gap.get("practical_project_ideas", [])))
            )
            saved_gaps.append(gap_id)
        conn.commit()
        conn.close()
        return saved_gaps

    @staticmethod
    def get_by_user(user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM skill_gaps WHERE user_id = ? ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, created_at DESC",
            (user_id,)
        )
        rows = cursor.fetchall()
        conn.close()
        result = []
        for r in rows:
            d = dict(r)
            for k in ["free_resources", "practical_project_ideas"]:
                try:
                    d[k] = json.loads(d[k])
                except Exception:
                    d[k] = []
            result.append(d)
        return result

    @staticmethod
    def toggle_completed(gap_id: str, user_id: str):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT completed FROM skill_gaps WHERE id = ? AND user_id = ?", (gap_id, user_id))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return None
        new_val = 0 if row["completed"] == 1 else 1
        cursor.execute("UPDATE skill_gaps SET completed = ? WHERE id = ? AND user_id = ?", (new_val, gap_id, user_id))
        conn.commit()
        conn.close()
        return new_val
