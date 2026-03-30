from modules.ranker import build_ranked_results
from modules.scorer import get_keywords, score_resumes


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
