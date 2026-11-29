import sys
import os

# Auto-detect and switch to virtual environment if running with system python
try:
    import flask
except ImportError:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    venv_py = os.path.join(base_dir, "venv", "bin", "python")
    if os.path.exists(venv_py) and os.path.realpath(sys.executable) != os.path.realpath(venv_py):
        print(f"[*] Switching to virtual environment Python: {venv_py}")
        os.execv(venv_py, [venv_py] + sys.argv)
    else:
        print("\n" + "=" * 60)
        print("❌ [ERROR] Flask is not installed in this Python environment.")
        print("Please activate your virtual environment before running:")
        print("    source venv/bin/activate")
        print("    python app.py")
        print("\nOr install dependencies:")
        print("    pip install -r requirements.txt")
        print("=" * 60 + "\n")
        sys.exit(1)

from flask import Flask, request, jsonify, render_template, g, send_from_directory
from flask_cors import CORS
from dotenv import load_dotenv
import json

from config import Config
from models.database import init_db, is_postgres
from models.repositories import (
    UserRepository, ResumeRepository, JobRepository, AnalysisRepository, RoadmapRepository
)
from services.auth_service import (
    hash_password, verify_password, generate_auth_token, require_auth, optional_auth
)
from services.file_validator import validate_uploaded_file
from utils.parser import parse_resume_file
from services.matcher import ResumeMatcherService
from services.resume_analyzer import analyze_resume_quality
from services.optimizer_service import ResumeOptimizerService
from services.comparator_service import JobComparatorService
from services.roadmap_service import RoadmapService

load_dotenv()

# Initialize Database tables if not already present
init_db()

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)

# Initialize Services (Lazy Gemini initialization inside)
matcher_service = ResumeMatcherService()
optimizer_service = ResumeOptimizerService()
comparator_service = JobComparatorService()
roadmap_service = RoadmapService()

# -------------------------------------------------------------
# Base & Health Routes
# -------------------------------------------------------------

@app.route("/")
def index():
    return render_template("index.html")

@app.route("/manifest.webmanifest")
def manifest():
    return send_from_directory(app.static_folder, "manifest.webmanifest", mimetype="application/manifest+json")

@app.route("/sw.js")
def service_worker():
    return send_from_directory(app.static_folder, "sw.js", mimetype="application/javascript")

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "healthy",
        "service": "CareerMatch AI Platform",
        "version": "2.0.0",
        "gemini_model": Config.GEMINI_MODEL,
        "database": "PostgreSQL" if is_postgres() else "SQLite"
    })

# -------------------------------------------------------------
# Authentication Routes
# -------------------------------------------------------------

@app.route("/api/auth/register", methods=["POST"])
def register():
    try:
        data = request.get_json() or {}
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")
        full_name = data.get("full_name", "").strip()
        target_role = data.get("target_role", "").strip()

        if not email or not password or not full_name:
            return jsonify({"error": "Full name, email, and password are required."}), 400

        if len(password) < 6:
            return jsonify({"error": "Password must be at least 6 characters long."}), 400

        existing = UserRepository.get_by_email(email)
        if existing:
            return jsonify({"error": "An account with this email already exists."}), 409

        hashed = hash_password(password)
        user = UserRepository.create_user(email, hashed, full_name, target_role)
        token = generate_auth_token(user["id"])

        return jsonify({
            "message": "Account created successfully.",
            "token": token,
            "user": user
        }), 201
    except Exception:
        app.logger.exception("Registration failed")
        return jsonify({"error": "We couldn't create your account right now. Please try again."}), 500

@app.route("/api/auth/login", methods=["POST"])
def login():
    try:
        data = request.get_json() or {}
        email = data.get("email", "").strip().lower()
        password = data.get("password", "")

        if not email or not password:
            return jsonify({"error": "Email and password are required."}), 400

        user_record = UserRepository.get_by_email(email)
        if not user_record or not verify_password(password, user_record["password_hash"]):
            return jsonify({"error": "Invalid email or password."}), 401

        token = generate_auth_token(user_record["id"])
        user_data = {
            "id": user_record["id"],
            "email": user_record["email"],
            "full_name": user_record["full_name"],
            "target_role": user_record.get("target_role", ""),
            "created_at": user_record["created_at"]
        }

        return jsonify({
            "message": "Login successful.",
            "token": token,
            "user": user_data
        })
    except Exception:
        app.logger.exception("Login failed")
        return jsonify({"error": "We couldn't sign you in right now. Please try again."}), 500

@app.route("/api/auth/me", methods=["GET"])
@require_auth
def get_current_user():
    user = g.user
    resumes = ResumeRepository.get_all_for_user(g.user_id)
    history = AnalysisRepository.get_history_for_user(g.user_id)
    gaps = RoadmapRepository.get_by_user(g.user_id)

    return jsonify({
        "user": user,
        "stats": {
            "total_resumes": len(resumes),
            "total_analyses": len(history),
            "total_skill_gaps": len(gaps),
            "completed_skills": sum(1 for item in gaps if item.get("completed") == 1)
        }
    })

@app.route("/api/auth/profile", methods=["PUT"])
@require_auth
def update_profile():
    data = request.get_json() or {}
    full_name = data.get("full_name", g.user["full_name"])
    target_role = data.get("target_role", g.user.get("target_role", ""))
    updated = UserRepository.update_profile(g.user_id, full_name, target_role)
    return jsonify({"message": "Profile updated successfully.", "user": updated})

# -------------------------------------------------------------
# File Upload & Validation
# -------------------------------------------------------------

@app.route("/api/upload", methods=["POST"])
@optional_auth
def upload_resume():
    try:
        if "file" not in request.files:
            return jsonify({"error": "No file uploaded. Please select a file."}), 400

        file = request.files["file"]
        is_valid, err_msg, sanitized_name, ext = validate_uploaded_file(file)
        if not is_valid:
            return jsonify({"error": err_msg}), 400

        extracted_text = parse_resume_file(file)
        if not extracted_text:
            return jsonify({"error": "No readable text could be extracted from this document."}), 400

        # Perform quick quality assessment
        ats_audit = analyze_resume_quality(extracted_text, ext)

        resume_id = None
        # If user is authenticated, persist resume to their private library
        if getattr(g, "user_id", None):
            saved = ResumeRepository.create_resume(
                user_id=g.user_id,
                filename=sanitized_name,
                file_type=ext,
                raw_text=extracted_text,
                quality_score=ats_audit["quality_score"],
                ats_score=ats_audit["ats_score"],
                parsed_data={"sections": ats_audit["sections"]}
            )
            resume_id = saved["id"]

        return jsonify({
            "text": extracted_text,
            "filename": sanitized_name,
            "file_type": ext,
            "resume_id": resume_id,
            "ats_compatibility": ats_audit
        })
    except Exception:
        app.logger.exception("Upload processing failed")
        return jsonify({"error": "We couldn't process that file. Please try another PDF, DOCX, or TXT document."}), 500

# -------------------------------------------------------------
# Core Match Analysis (Backward-compatible + Enterprise)
# -------------------------------------------------------------

@app.route("/api/match", methods=["POST"])
@optional_auth
def match_resume():
    try:
        data = request.get_json() or {}
        resume_text = data.get("resume") or data.get("resumeText")
        job_description = data.get("jobDescription") or data.get("jobDesc")
        company_name = data.get("companyName", "Target Company")
        job_title = data.get("jobTitle", "Target Role")
        resume_id = data.get("resume_id")

        if not resume_text or not job_description:
            return jsonify({"error": "Both resume text and job description are required."}), 400

        # Deep deterministic & semantic matching
        result = matcher_service.analyze_match(resume_text, job_description)

        # If user is authenticated, save analysis to database history
        if getattr(g, "user_id", None):
            # Save or reuse resume
            if not resume_id:
                res_record = ResumeRepository.create_resume(
                    user_id=g.user_id,
                    filename="Uploaded Resume",
                    file_type="txt",
                    raw_text=resume_text,
                    quality_score=result["ats_compatibility"]["quality_score"],
                    ats_score=result["ats_compatibility"]["ats_score"],
                    parsed_data=result.get("candidate_facts", {})
                )
                resume_id = res_record["id"]

            # Save job description
            job_record = JobRepository.create_job(
                user_id=g.user_id,
                job_title=result.get("job_title") or job_title,
                company_name=result.get("company_name") or company_name,
                raw_text=job_description,
                extracted_skills=result.get("missing_skills", []) + result.get("matched_skills", [])
            )

            # Save Match Analysis
            analysis_record = AnalysisRepository.create_analysis(
                user_id=g.user_id,
                resume_id=resume_id,
                job_id=job_record["id"],
                overall_score=result["match_score"],
                breakdown_scores=result["breakdown_scores"],
                matched_skills=result["matched_skills"],
                missing_skills=result["missing_skills"],
                related_skills=result["related_skills"],
                eligibility_summary=result["summary"],
                detailed_explanation=result["detailed_explanation"]
            )
            result["analysis_id"] = analysis_record["id"]

            # Save Roadmap Skill Gaps to User Roadmap
            if result.get("learning_roadmap"):
                RoadmapRepository.create_skill_gaps(
                    analysis_id=analysis_record["id"],
                    user_id=g.user_id,
                    gaps=result["learning_roadmap"]
                )

        return jsonify(result)
    except Exception:
        app.logger.exception("Match evaluation failed")
        return jsonify({"error": "We couldn't complete the match analysis right now. Please try again."}), 500

# -------------------------------------------------------------
# Resume Analyzer Routes
# -------------------------------------------------------------

@app.route("/api/resume/analyze", methods=["POST"])
@optional_auth
def analyze_resume_endpoint():
    try:
        data = request.get_json() or {}
        resume_text = data.get("resume") or data.get("text")
        if not resume_text:
            return jsonify({"error": "Resume text is required."}), 400

        audit = analyze_resume_quality(resume_text)
        facts = matcher_service.gemini.extract_resume_facts(resume_text)

        return jsonify({
            "quality_audit": audit,
            "extracted_facts": facts
        })
    except Exception:
        app.logger.exception("Resume analysis failed")
        return jsonify({"error": "We couldn't complete the resume audit right now. Please try again."}), 500

@app.route("/api/resumes", methods=["GET"])
@require_auth
def list_user_resumes():
    resumes = ResumeRepository.get_all_for_user(g.user_id)
    return jsonify({"resumes": resumes})

@app.route("/api/resumes/<resume_id>", methods=["GET"])
@require_auth
def get_resume_detail(resume_id):
    resume = ResumeRepository.get_by_id(resume_id, g.user_id)
    if not resume:
        return jsonify({"error": "Resume not found."}), 404
    versions = ResumeRepository.get_versions(resume_id, g.user_id)
    resume["versions"] = versions
    return jsonify({"resume": resume})

@app.route("/api/resumes/<resume_id>", methods=["DELETE"])
@require_auth
def delete_resume_endpoint(resume_id):
    deleted = ResumeRepository.delete_resume(resume_id, g.user_id)
    if not deleted:
        return jsonify({"error": "Resume not found or could not be deleted."}), 404
    return jsonify({"message": "Resume deleted successfully."})

# -------------------------------------------------------------
# Resume Optimizer Routes
# -------------------------------------------------------------

@app.route("/api/optimizer/bullet", methods=["POST"])
def optimize_bullet():
    try:
        data = request.get_json() or {}
        bullet = data.get("bullet", "").strip()
        target_role = data.get("target_role", "")
        if not bullet:
            return jsonify({"error": "Bullet point text is required."}), 400

        result = optimizer_service.optimize_bullet_point(bullet, target_role)
        return jsonify(result)
    except Exception:
        app.logger.exception("Bullet optimization failed")
        return jsonify({"error": "We couldn't rewrite that bullet point right now. Please try again."}), 500

@app.route("/api/optimizer/summary", methods=["POST"])
def optimize_summary():
    try:
        data = request.get_json() or {}
        summary = data.get("summary", "").strip()
        target_role = data.get("target_role", "Software Engineer")
        top_skills = data.get("skills", [])

        result = optimizer_service.optimize_summary(summary, target_role, top_skills)
        return jsonify(result)
    except Exception:
        app.logger.exception("Summary optimization failed")
        return jsonify({"error": "We couldn't optimize your summary right now. Please try again."}), 500

@app.route("/api/resumes/<resume_id>/save-version", methods=["POST"])
@require_auth
def save_resume_version(resume_id):
    try:
        data = request.get_json() or {}
        optimized_text = data.get("text", "")
        changelog = data.get("changelog", "Bullet point improvements")

        if not optimized_text:
            return jsonify({"error": "Optimized text is required."}), 400

        version = ResumeRepository.save_version(resume_id, g.user_id, optimized_text, changelog)
        return jsonify({"message": "Resume version saved successfully.", "version": version})
    except Exception:
        app.logger.exception("Failed to save resume version")
        return jsonify({"error": "We couldn't save this resume version right now. Please try again."}), 500

# -------------------------------------------------------------
# Multiple Job Comparison Routes
# -------------------------------------------------------------

@app.route("/api/jobs/compare", methods=["POST"])
@optional_auth
def compare_jobs():
    try:
        data = request.get_json() or {}
        resume_text = data.get("resume")
        jobs = data.get("jobs", [])

        if not resume_text:
            return jsonify({"error": "Resume text is required."}), 400
        if not jobs or not isinstance(jobs, list) or len(jobs) < 1:
            return jsonify({"error": "At least one job description is required for comparison."}), 400

        comparison_results = comparator_service.compare_multiple_jobs(resume_text, jobs)
        return jsonify({"comparisons": comparison_results, "total_compared": len(comparison_results)})
    except Exception:
        app.logger.exception("Job comparison failed")
        return jsonify({"error": "We couldn't complete the job comparison right now. Please try again."}), 500

# -------------------------------------------------------------
# Skill Roadmap & Analysis History Routes
# -------------------------------------------------------------

@app.route("/api/roadmap", methods=["GET"])
@require_auth
def get_user_roadmap():
    gaps = RoadmapRepository.get_by_user(g.user_id)
    return jsonify({"roadmap": gaps})

@app.route("/api/roadmap/<gap_id>/toggle", methods=["POST"])
@require_auth
def toggle_roadmap_skill(gap_id):
    new_state = RoadmapRepository.toggle_completed(gap_id, g.user_id)
    if new_state is None:
        return jsonify({"error": "Skill gap item not found."}), 404
    return jsonify({"message": "Skill progress updated.", "completed": new_state})

@app.route("/api/history", methods=["GET"])
@require_auth
def get_analysis_history():
    history = AnalysisRepository.get_history_for_user(g.user_id)
    return jsonify({"history": history})

@app.route("/api/history/<analysis_id>", methods=["GET"])
@require_auth
def get_analysis_detail(analysis_id):
    analysis = AnalysisRepository.get_by_id(analysis_id, g.user_id)
    if not analysis:
        return jsonify({"error": "Analysis report not found."}), 404
    return jsonify({"analysis": analysis})

@app.route("/api/history/<analysis_id>", methods=["DELETE"])
@require_auth
def delete_analysis_record(analysis_id):
    deleted = AnalysisRepository.delete_analysis(analysis_id, g.user_id)
    if not deleted:
        return jsonify({"error": "Analysis report not found."}), 404
    return jsonify({"message": "Analysis report deleted successfully."})

if __name__ == "__main__":
    import socket

    def is_port_in_use(port_num):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(("127.0.0.1", port_num)) == 0

    desired_port = int(os.environ.get("PORT", 5000))
    port = desired_port

    # If the desired port is in use and not set explicitly via environment variable
    if "PORT" not in os.environ and is_port_in_use(desired_port):
        print(f"[*] Port {desired_port} is already in use (common with macOS AirPlay Receiver).")
        for alt in [5001, 8000, 8080]:
            if not is_port_in_use(alt):
                port = alt
                break

    print("\n" + "=" * 60)
    print("🚀 CareerMatch AI Platform is starting up!")
    print(f"📍 Web Interface: http://localhost:{port}")
    print(f"📡 API Health:    http://localhost:{port}/api/health")
    print("🛑 Press Ctrl+C to stop the server")
    print("=" * 60 + "\n", flush=True)

    app.run(host="0.0.0.0", port=port, debug=False)
