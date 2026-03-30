from modules.scorer import get_keywords


def build_ranked_results(jd_text: str, resume_records: list[dict], scores: list[float]) -> list[dict]:
    results = []

    for record, score in zip(resume_records, scores):
        matched_keywords, missing_keywords = get_keywords(jd_text, record["clean_text"])
        results.append(
            {
                "name": record["name"],
                "score": round(score, 2),
                "matched": ", ".join(matched_keywords),
                "missing": ", ".join(missing_keywords),
            }
        )

    results.sort(key=lambda item: item["score"], reverse=True)
    for index, result in enumerate(results, start=1):
        result["rank"] = index

    return results
