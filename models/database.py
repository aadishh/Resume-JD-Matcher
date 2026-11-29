import sqlite3
import os
from urllib.parse import urlparse, parse_qsl, urlencode, urlunparse
from config import Config

_DDL_LOCK_ID = 84729103


def _get_postgres_url() -> str:
    """Return normalized PostgreSQL DSN if DATABASE_URL targets PostgreSQL, else ''."""
    url = (Config.DATABASE_URL or "").strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://"):]
    if not url.startswith("postgresql://"):
        return ""

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if "neon.tech" in host:
        query_params = dict(parse_qsl(parsed.query, keep_blank_values=True))
        if "sslmode" not in query_params:
            query_params["sslmode"] = "require"
            parsed = parsed._replace(query=urlencode(query_params))
            url = urlunparse(parsed)
    return url


def is_postgres() -> bool:
    """Return True when the active database backend is PostgreSQL."""
    return bool(_get_postgres_url())


def _adapt_placeholders(query: str) -> str:
    """Convert SQLite '?' placeholders to PostgreSQL '%s' outside string literals."""
    out = []
    in_single_quote = False
    i = 0
    n = len(query)
    while i < n:
        ch = query[i]
        if ch == "'":
            out.append(ch)
            if in_single_quote and i + 1 < n and query[i + 1] == "'":
                out.append("'")
                i += 2
                continue
            in_single_quote = not in_single_quote
        elif ch == "?" and not in_single_quote:
            out.append("%s")
        else:
            out.append(ch)
        i += 1
    return "".join(out)


class _PostgresCursor:
    """Cursor wrapper translating SQLite '?' placeholders to PostgreSQL '%s'."""

    def __init__(self, cursor):
        self._cursor = cursor

    def execute(self, query, params=None):
        adapted = _adapt_placeholders(query)
        if params is None:
            return self._cursor.execute(adapted)
        return self._cursor.execute(adapted, params)

    def fetchone(self):
        return self._cursor.fetchone()

    def fetchall(self):
        return self._cursor.fetchall()

    @property
    def rowcount(self):
        return self._cursor.rowcount

    def close(self):
        return self._cursor.close()

    def __getattr__(self, name):
        return getattr(self._cursor, name)


class _PostgresConnection:
    """Connection wrapper exposing a sqlite3-compatible interface over psycopg2."""

    def __init__(self, conn, dict_cursor_factory):
        self._conn = conn
        self._dict_cursor_factory = dict_cursor_factory

    def cursor(self):
        return _PostgresCursor(self._conn.cursor(cursor_factory=self._dict_cursor_factory))

    def execute(self, query, params=None):
        cur = self.cursor()
        cur.execute(query, params)
        return cur

    def commit(self):
        return self._conn.commit()

    def rollback(self):
        return self._conn.rollback()

    def close(self):
        return self._conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.rollback()
        else:
            self.commit()
        self.close()


def get_db_connection():
    """Return a database connection configured with dictionary-like row access."""
    pg_url = _get_postgres_url()
    if pg_url:
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
        except ImportError as exc:
            raise RuntimeError(
                "PostgreSQL DATABASE_URL is configured, but psycopg2-binary is not installed. "
                "Install dependencies with: pip install -r requirements.txt"
            ) from exc
        conn = psycopg2.connect(pg_url, connect_timeout=15)
        return _PostgresConnection(conn, RealDictCursor)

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
    postgres = is_postgres()
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        if postgres:
            # Serialize concurrent DDL across Gunicorn workers safely (works with Neon pooler)
            cursor.execute("SELECT pg_advisory_xact_lock(?);", (_DDL_LOCK_ID,))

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
    finally:
        conn.close()

if __name__ == "__main__":
    init_db()
    print("Database initialized successfully.")
