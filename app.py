import os
import uuid
from pathlib import Path

import pandas as pd
from flask import Flask, flash, jsonify, redirect, render_template, request, send_file, session, url_for
from werkzeug.utils import secure_filename

from config import Config
from modules.extractor import extract_text
from modules.preprocessor import preprocess
from modules.ranker import build_ranked_results
from modules.scorer import score_resumes


BASE_DIR = Path(__file__).resolve().parent
app = Flask(__name__)
app.config.from_object(Config)

UPLOAD_DIR = BASE_DIR / app.config["UPLOAD_FOLDER"]
REPORT_DIR = BASE_DIR / app.config["REPORT_FOLDER"]
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)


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
    return results, uploaded_count, None


@app.route("/")
def index():
    return render_template("index.html")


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
