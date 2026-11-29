import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "careermatch-ai-insecure-secret-key-change-in-prod-2025")
    JWT_SECRET = os.getenv("JWT_SECRET", "careermatch-jwt-secret-key-change-in-prod-2025")
    JWT_EXPIRATION_HOURS = int(os.getenv("JWT_EXPIRATION_HOURS", 72))
    
    # Database
    DATABASE_PATH = os.getenv("DATABASE_PATH", os.path.join(os.path.dirname(__file__), "careermatch.db"))
    DATABASE_URL = os.getenv("DATABASE_URL") or f"sqlite:///{DATABASE_PATH}"
    
    # Google Gemini AI
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
    GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    
    # Upload limits
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16 MB max
    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
    
    # Scoring weights (deterministic rubric summing to 100)
    SCORING_WEIGHTS = {
        "skills": 0.45,       # 45% skills match (exact + related)
        "experience": 0.25,   # 25% experience / seniority match
        "education": 0.15,    # 15% educational qualifications match
        "domain": 0.15        # 15% domain / projects relevance
    }
