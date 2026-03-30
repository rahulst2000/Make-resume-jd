from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def score_resumes(jd_text: str, resume_texts: list[str]) -> list[float]:
    if not jd_text or not resume_texts:
        return [0.0 for _ in resume_texts]

    corpus = [jd_text] + resume_texts
    vectorizer = TfidfVectorizer(ngram_range=(1, 2))
    tfidf_matrix = vectorizer.fit_transform(corpus)
    similarity_scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).flatten()
    return [round(float(score) * 100, 2) for score in similarity_scores]


def get_keywords(jd_text: str, resume_text: str, limit: int = 12) -> tuple[list[str], list[str]]:
    jd_tokens = [token for token in jd_text.split() if token]
    resume_tokens = {token for token in resume_text.split() if token}

    if not jd_tokens:
        return [], []

    jd_frequency = Counter(jd_tokens)
    ranked_keywords = [keyword for keyword, _ in jd_frequency.most_common()]

    matched = [keyword for keyword in ranked_keywords if keyword in resume_tokens]
    missing = [keyword for keyword in ranked_keywords if keyword not in resume_tokens]
    return matched[:limit], missing[:limit]
