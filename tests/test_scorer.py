import sqlite3
from pathlib import Path
from io import BytesIO

from docx import Document
from modules.ranker import build_ranked_results
from modules.scorer import get_keywords, score_resumes
from modules.tailor import tailor_resume


def test_score_resumes_returns_higher_score_for_closer_match():
    jd_text = "python flask sql machine learning data analysis"
    resume_texts = [
        "python flask sql machine learning data analysis",
        "graphic design adobe illustrator branding",
    ]

    scores = score_resumes(jd_text, resume_texts)

    assert len(scores) == 2
    assert scores[0] > scores[1]
    assert scores[0] > 90


def test_get_keywords_returns_overlap_and_gaps():
    matched, missing = get_keywords(
        "python flask sql communication leadership",
        "python sql teamwork",
    )

    assert "python" in matched
    assert "flask" in missing


def test_build_ranked_results_sorts_by_score_descending():
    results = build_ranked_results(
        "python flask sql",
        [
          {"name": "resume_a.pdf", "clean_text": "python flask sql"},
          {"name": "resume_b.pdf", "clean_text": "communication sales"},
        ],
        [92.5, 15.0],
    )

    assert results[0]["name"] == "resume_a.pdf"
    assert results[0]["rank"] == 1
    assert results[1]["rank"] == 2


def test_api_rank_returns_validation_error(client):
    response = client.post("/api/rank", data={})

    assert response.status_code == 400
    assert response.get_json()["ok"] is False


def test_tailor_resume_ai_mode_returns_keywords_and_draft():
    result = tailor_resume(
        "Python Flask SQL machine learning communication leadership",
        "Built Flask APIs for analytics and improved SQL reporting for stakeholders.",
        "python flask sql machine learning communication leadership",
        "built flask apis analytics improved sql reporting stakeholders",
        "ai",
    )

    assert result["mode"] == "ai"
    assert "python" in result["priority_keywords"]
    assert result["tailored_resume"]
    assert any("Using the built-in local draft instead." in note for note in result["editing_notes"])


def test_api_tailor_returns_manual_mode_payload(client):
    response = client.post(
        "/api/tailor",
        data={
            "job_description": "Python Flask SQL machine learning communication leadership",
            "resume_text": "Built Flask APIs and SQL dashboards for cross-functional teams.",
            "mode": "manual",
        },
    )

    payload = response.get_json()

    assert response.status_code == 200
    assert payload["ok"] is True
    assert payload["result"]["mode"] == "manual"


def test_api_db_status_returns_counts(client):
    response = client.get("/api/db-status")
    payload = response.get_json()

    assert response.status_code == 200
    assert payload["ok"] is True
    assert "counts" in payload


def test_api_tailor_persists_session_in_database(client):
    response = client.post(
        "/api/tailor",
        data={
            "job_description": "Python Flask SQL machine learning communication leadership",
            "resume_text": "Built Flask APIs and SQL dashboards for cross-functional teams.",
            "mode": "manual",
        },
    )

    assert response.status_code == 200

    db_path = Path(client.application.root_path) / client.application.config["DATABASE_PATH"]
    with sqlite3.connect(db_path) as connection:
        saved_rows = connection.execute("SELECT COUNT(*) FROM tailor_sessions").fetchone()[0]

    assert saved_rows == 1


def test_api_tailor_accepts_uploaded_resume_file(client):
    buffer = BytesIO()
    document = Document()
    document.add_paragraph("Built Flask APIs and SQL dashboards for analytics teams.")
    document.save(buffer)
    buffer.seek(0)

    response = client.post(
        "/api/tailor",
        data={
            "job_description": "Python Flask SQL analytics communication",
            "resume_file": (buffer, "resume_upload.docx"),
            "mode": "manual",
        },
        content_type="multipart/form-data",
    )

    payload = response.get_json()

    assert response.status_code == 200
    assert payload["ok"] is True
    assert payload["result"]["source_resume_name"] == "resume_upload.docx"
    assert payload["result"]["tailored_resume"]
