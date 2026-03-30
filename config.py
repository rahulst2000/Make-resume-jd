import os


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "resume-ranker-dev-key")
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    UPLOAD_FOLDER = "uploads"
    REPORT_FOLDER = "reports"
    ALLOWED_EXTENSIONS = {"pdf", "docx"}
