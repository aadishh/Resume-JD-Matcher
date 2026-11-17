import sqlite3
import json
import os
from datetime import datetime
from config import Config

def get_db_connection():
    """Return a database connection configured with dictionary row factory."""
    db_path = Config.DATABASE_PATH
    db_dir = os.path.dirname(db_path)
    if db_dir:
        os.makedirs(db_dir, exist_ok=True)
    conn = sqlite3.connect(db_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db():
    """Initialize database tables with full multi-tenancy, constraints, and indexes."""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Users Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id TEXT PRIMARY KEY,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            full_name TEXT NOT NULL,
            target_role TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email);")

    # 2. Resumes Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resumes (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            filename TEXT NOT NULL,
            file_type TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            quality_score INTEGER DEFAULT 0,
            ats_score INTEGER DEFAULT 0,
            parsed_data TEXT DEFAULT '{}',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_resumes_user ON resumes(user_id);")

    # 3. Resume Versions Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS resume_versions (
            id TEXT PRIMARY KEY,
            resume_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            version_num INTEGER NOT NULL,
            optimized_text TEXT NOT NULL,
            changelog TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_versions_resume ON resume_versions(resume_id);")

    # 4. Job Descriptions Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS job_descriptions (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            company_name TEXT DEFAULT 'Target Company',
            job_title TEXT NOT NULL,
            raw_text TEXT NOT NULL,
            extracted_skills TEXT DEFAULT '[]',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_jd_user ON job_descriptions(user_id);")

    # 5. Match Analyses Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS match_analyses (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            resume_id TEXT NOT NULL,
            job_id TEXT,
            overall_score INTEGER NOT NULL,
            breakdown_scores TEXT DEFAULT '{}',
            matched_skills TEXT DEFAULT '[]',
            missing_skills TEXT DEFAULT '[]',
            related_skills TEXT DEFAULT '[]',
            eligibility_summary TEXT NOT NULL,
            detailed_explanation TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (resume_id) REFERENCES resumes(id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analyses_user ON match_analyses(user_id);")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_analyses_created ON match_analyses(created_at DESC);")

    # 6. Skill Gaps & Learning Roadmaps Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS skill_gaps (
            id TEXT PRIMARY KEY,
            analysis_id TEXT NOT NULL,
            user_id TEXT NOT NULL,
            skill_name TEXT NOT NULL,
            priority TEXT DEFAULT 'Medium',
            why_it_matters TEXT NOT NULL,
            free_resources TEXT DEFAULT '[]',
            practical_project_ideas TEXT DEFAULT '[]',
            completed INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (analysis_id) REFERENCES match_analyses(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_gaps_user ON skill_gaps(user_id);")

    # 7. Saved Jobs Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS saved_jobs (
            id TEXT PRIMARY KEY,
            user_id TEXT NOT NULL,
            job_id TEXT,
            title TEXT NOT NULL,
            company TEXT NOT NULL,
            url TEXT DEFAULT '',
            status TEXT DEFAULT 'Saved',
            notes TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        );
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_saved_jobs_user ON saved_jobs(user_id);")

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
