import os
import uuid
from pathlib import Path

import pandas as pd
from flask import Flask, abort, flash, jsonify, redirect, render_template, request, send_file, session, url_for
from dotenv import load_dotenv
from werkzeug.utils import secure_filename

load_dotenv()

from config import Config
from modules.database import get_counts, init_db, save_ranking_session, save_tailor_session
from modules.extractor import extract_text
from modules.preprocessor import preprocess
from modules.ranker import build_ranked_results
from modules.scorer import score_resumes
from modules.tailor import tailor_resume


BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config.from_object(Config)

UPLOAD_DIR = BASE_DIR / app.config["UPLOAD_FOLDER"]
REPORT_DIR = BASE_DIR / app.config["REPORT_FOLDER"]
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


def get_database_path() -> Path:
    configured_path = Path(app.config["DATABASE_PATH"])
    return configured_path if configured_path.is_absolute() else BASE_DIR / configured_path


init_db(get_database_path())


def allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in app.config["ALLOWED_EXTENSIONS"]


def save_report(results: list[dict]) -> str:
    report_id = f"{uuid.uuid4().hex}.csv"
    report_path = REPORT_DIR / report_id
    pd.DataFrame(results).to_csv(report_path, index=False)
    session["report_id"] = report_id
    return report_id


def wants_json_response() -> bool:
    accepted = request.accept_mimetypes
    return request.path.startswith("/api/") or accepted.best == "application/json"


def process_uploaded_resumes(job_description: str, files: list) -> tuple[list[dict], int, str | None]:
    if not job_description:
        return [], 0, "Please provide a job description before ranking resumes."

    if not files or all(not file.filename for file in files):
        return [], 0, "Please upload at least one resume file."

    uploaded_count = 0
    resume_records = []

    for file in files:
        if not file or not file.filename:
            continue

        filename = secure_filename(file.filename)
        if not allowed_file(filename):
            continue

        file.stream.seek(0, os.SEEK_END)
        file_size = file.stream.tell()
        file.stream.seek(0)

        if file_size > app.config["MAX_CONTENT_LENGTH"]:
            continue

        unique_name = f"{uuid.uuid4().hex}_{filename}"
        saved_path = UPLOAD_DIR / unique_name
        file.save(saved_path)

        raw_text = extract_text(saved_path)
        clean_text = preprocess(raw_text)
        if not clean_text:
            continue

        resume_records.append(
            {
                "name": filename,
                "raw_text": raw_text,
                "clean_text": clean_text,
            }
        )
        uploaded_count += 1

    if not resume_records:
        return [], 0, "No valid resumes were processed. Please upload readable PDF or DOCX files."

    clean_jd = preprocess(job_description)
    resume_texts = [record["clean_text"] for record in resume_records]
    scores = score_resumes(clean_jd, resume_texts)
    results = build_ranked_results(clean_jd, resume_records, scores)
    save_report(results)
    db_path = get_database_path()
    init_db(db_path)
    save_ranking_session(db_path, job_description, uploaded_count, results)
    return results, uploaded_count, None


def extract_uploaded_resume_text(file) -> tuple[str, str | None]:
    if not file or not file.filename:
        return "", None

    filename = secure_filename(file.filename)
    if not allowed_file(filename):
        return "", "Please upload a PDF or DOCX file for the resume editor."

    file.stream.seek(0, os.SEEK_END)
    file_size = file.stream.tell()
    file.stream.seek(0)
    if file_size > app.config["MAX_CONTENT_LENGTH"]:
        return "", "The uploaded resume is too large. Please keep it under 5 MB."

    unique_name = f"{uuid.uuid4().hex}_{filename}"
    saved_path = UPLOAD_DIR / unique_name
    file.save(saved_path)
    raw_text = extract_text(saved_path)
    if not raw_text.strip():
        return "", "The uploaded resume could not be read. Please use a text-based PDF or DOCX file."

    return raw_text, None


def generate_tailored_resume(job_description: str, raw_resume: str, mode: str, resume_filename: str | None = None) -> tuple[dict | None, str | None]:
    selected_mode = mode if mode in {"ai", "manual"} else "ai"

    if not job_description.strip():
        return None, "Please provide a job description for tailoring."

    if not raw_resume.strip():
        return None, "Please paste resume text before generating an edited version."

    clean_jd = preprocess(job_description)
    clean_resume = preprocess(raw_resume)
    if not clean_resume:
        return None, "The resume text could not be processed. Please paste a clearer text version."

    tailored = tailor_resume(job_description, raw_resume, clean_jd, clean_resume, selected_mode)
    tailored["source_resume_name"] = resume_filename or "pasted_resume.txt"
    db_path = get_database_path()
    init_db(db_path)
    save_tailor_session(db_path, selected_mode, job_description, raw_resume, tailored)
    return tailored, None


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/<path:filename>")
def serve_root_verification_file(filename: str):
    if not filename.startswith("google") or not filename.endswith(".html"):
        abort(404)

    target_path = BASE_DIR / filename
    if not target_path.exists():
        abort(404)

    return send_file(target_path, mimetype="text/html")


@app.route("/upload", methods=["POST"])
@app.route("/rank", methods=["POST"])
def rank():
    job_description = (request.form.get("job_description") or "").strip()
    files = request.files.getlist("resumes")
    results, uploaded_count, error_message = process_uploaded_resumes(job_description, files)

    if error_message:
        flash(error_message, "error")
        return redirect(url_for("index"))

    return render_template(
        "results.html",
        results=results,
        job_description=job_description,
        uploaded_count=uploaded_count,
    )


@app.route("/api/rank", methods=["POST"])
def api_rank():
    job_description = (request.form.get("job_description") or "").strip()
    files = request.files.getlist("resumes")
    results, uploaded_count, error_message = process_uploaded_resumes(job_description, files)

    if error_message:
        return jsonify({"ok": False, "error": error_message}), 400

    return jsonify(
        {
            "ok": True,
            "uploaded_count": uploaded_count,
            "download_url": url_for("download"),
            "results": results,
        }
    )


@app.route("/api/tailor", methods=["POST"])
def api_tailor():
    job_description = (request.form.get("job_description") or "").strip()
    resume_text = (request.form.get("resume_text") or "").strip()
    resume_file = request.files.get("resume_file")
    mode = (request.form.get("mode") or "ai").strip().lower()

    resume_filename = None
    if resume_file and resume_file.filename:
        extracted_text, upload_error = extract_uploaded_resume_text(resume_file)
        if upload_error:
            return jsonify({"ok": False, "error": upload_error}), 400
        resume_text = extracted_text
        resume_filename = secure_filename(resume_file.filename)

    tailored_payload, error_message = generate_tailored_resume(job_description, resume_text, mode, resume_filename=resume_filename)
    if error_message:
        return jsonify({"ok": False, "error": error_message}), 400

    return jsonify({"ok": True, "result": tailored_payload})


@app.route("/api/db-status", methods=["GET"])
def api_db_status():
    db_path = get_database_path()
    init_db(db_path)
    counts = get_counts(db_path)
    return jsonify(
        {
            "ok": True,
            "database_path": str(db_path),
            "counts": counts,
        }
    )


@app.route("/download", methods=["GET"])
def download():
    report_id = session.get("report_id")
    if not report_id:
        flash("No report is available yet. Rank resumes first.", "error")
        return redirect(url_for("index"))

    report_path = REPORT_DIR / report_id
    if not report_path.exists():
        flash("The report is no longer available. Please generate it again.", "error")
        return redirect(url_for("index"))

    return send_file(report_path, as_attachment=True, download_name="resume_rankings.csv")


if __name__ == "__main__":
    app.run(debug=True)
