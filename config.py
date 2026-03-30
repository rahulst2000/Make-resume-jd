import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "resume-ranker-dev-key")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    UPLOAD_FOLDER = "uploads"
    REPORT_FOLDER = "reports"
    DATABASE_PATH = os.getenv("DATABASE_PATH", "resume_ranker.db")
    ALLOWED_EXTENSIONS = {"pdf", "docx"}
    AI_API_HOST = os.getenv("AI_API_HOST", "").strip()
    AI_API_URL = os.getenv("AI_API_URL", "").strip()
    AI_API_KEY = os.getenv("AI_API_KEY", "").strip()
    AI_MODEL = os.getenv("AI_MODEL", "").strip()
