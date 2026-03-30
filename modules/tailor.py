from collections import Counter
import json
import os
import re
from urllib import error, request


SECTION_HEADERS = (
    "summary",
    "profile",
    "skills",
    "experience",
    "projects",
    "education",
    "certifications",
    "achievements",
)


def _sentence_chunks(text: str) -> list[str]:
    normalized = text.replace("\r", "\n")
    raw_chunks = re.split(r"\n+|(?<=[.!?])\s+", normalized)
    chunks = [chunk.strip(" -\t") for chunk in raw_chunks if chunk and chunk.strip(" -\t")]
    return chunks


def _top_keywords(clean_jd: str, limit: int = 10) -> list[str]:
    tokens = [token for token in clean_jd.split() if len(token) > 2]
    return [keyword for keyword, _ in Counter(tokens).most_common(limit)]


def _prioritized_chunks(raw_resume: str, keywords: list[str], limit: int = 8) -> list[str]:
    chunks = _sentence_chunks(raw_resume)
    if not chunks:
        return []

    scored_chunks = []
    for chunk in chunks:
        lowered = chunk.lower()
        score = sum(2 for keyword in keywords if keyword in lowered)
        section_bonus = 1 if any(header in lowered for header in SECTION_HEADERS) else 0
        scored_chunks.append((score + section_bonus, len(chunk), chunk))

    scored_chunks.sort(key=lambda item: (item[0], item[1]), reverse=True)
    prioritized = [chunk for score, _, chunk in scored_chunks if score > 0]

    if len(prioritized) < limit:
        fallback = [chunk for _, _, chunk in scored_chunks if chunk not in prioritized]
        prioritized.extend(fallback[: max(0, limit - len(prioritized))])

    return prioritized[:limit]


def _missing_keywords(keywords: list[str], clean_resume: str, limit: int = 8) -> list[str]:
    resume_tokens = set(clean_resume.split())
    return [keyword for keyword in keywords if keyword not in resume_tokens][:limit]


def _matched_keywords(keywords: list[str], clean_resume: str, limit: int = 8) -> list[str]:
    resume_tokens = set(clean_resume.split())
    return [keyword for keyword in keywords if keyword in resume_tokens][:limit]


def _manual_draft(raw_resume: str, keywords: list[str], prioritized_chunks: list[str], missing_keywords: list[str]) -> str:
    ordered_skills = ", ".join(keywords[:8]) or "Add the most relevant job keywords here"
    highlights = "\n".join(f"- {chunk}" for chunk in prioritized_chunks[:5]) or "- Add the strongest resume bullet here"
    missing_line = ", ".join(missing_keywords) or "No major keyword gaps detected"

    return "\n".join(
        [
            "TARGET ROLE",
            "Align this resume to the job title and top responsibilities from the JD.",
            "",
            "PROFESSIONAL SUMMARY",
            "Rewrite this summary using the JD language while staying truthful to your experience.",
            "",
            "PRIORITY SKILLS",
            ordered_skills,
            "",
            "EXPERIENCE HIGHLIGHTS TO MOVE UP",
            highlights,
            "",
            "KEYWORDS TO ADD NATURALLY",
            missing_line,
            "",
            "CURRENT RESUME CONTENT",
            raw_resume.strip() or "Paste resume content here.",
        ]
    )


def _ai_draft(keywords: list[str], prioritized_chunks: list[str], missing_keywords: list[str], raw_resume: str) -> str:
    focus_line = ", ".join(keywords[:6]) or "role alignment, impact, ownership"
    summary = (
        "Results-oriented candidate aligned to "
        f"{focus_line}, with experience emphasizing execution, measurable outcomes, and JD-matched delivery."
    )
    highlights = "\n".join(f"- {chunk}" for chunk in prioritized_chunks[:6]) or "- Add the strongest evidence-based achievement here."
    bridge_line = ", ".join(missing_keywords[:5]) or "No major keyword gaps detected"

    return "\n".join(
        [
            "TAILORED SUMMARY",
            summary,
            "",
            "CORE JD-ALIGNED SKILLS",
            ", ".join(keywords[:10]),
            "",
            "PRIORITIZED EXPERIENCE BULLETS",
            highlights,
            "",
            "KEYWORDS TO WEAVE IN WHERE ACCURATE",
            bridge_line,
            "",
            "SOURCE RESUME",
            raw_resume.strip() or "Paste resume content here.",
        ]
    )


def _build_api_url() -> str:
    explicit_url = os.getenv("AI_API_URL", "").strip()
    if explicit_url:
        return explicit_url

    host = os.getenv("AI_API_HOST", "").strip().rstrip("/")
    if not host:
        return ""

    if host.endswith("/v1"):
        return f"{host}/chat/completions"

    return f"{host}/v1/chat/completions"


def _generate_api_draft(job_description: str, raw_resume: str, keywords: list[str], missing_keywords: list[str]) -> tuple[str | None, str | None]:
    api_url = _build_api_url()
    api_key = os.getenv("AI_API_KEY", "").strip()
    model = os.getenv("AI_MODEL", "").strip()

    if not api_url or not api_key or not model:
        return None, "AI API host, key, or model is not configured."

    prompt = (
        "Rewrite the resume so it better aligns with the job description while staying fully truthful. "
        "Keep the strongest evidence first, mirror the job language naturally, and do not invent experience. "
        "Return plain text only.\n\n"
        f"Priority keywords: {', '.join(keywords[:10]) or 'None'}\n"
        f"Potential gaps: {', '.join(missing_keywords[:8]) or 'None'}\n\n"
        f"Job description:\n{job_description.strip()}\n\n"
        f"Original resume:\n{raw_resume.strip()}"
    )
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are an expert resume editor. Produce concise, professional, ATS-friendly resume text "
                    "that remains faithful to the candidate's original experience."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
    }
    body = json.dumps(payload).encode("utf-8")
    req = request.Request(
        api_url,
        data=body,
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with request.urlopen(req, timeout=45) as response:
            raw_payload = response.read().decode("utf-8")
    except error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="ignore").strip()
        return None, f"AI API request failed with status {exc.code}. {details or 'No extra details returned.'}"
    except error.URLError as exc:
        return None, f"AI API host could not be reached: {exc.reason}"

    try:
        data = json.loads(raw_payload)
        content = data["choices"][0]["message"]["content"].strip()
    except (KeyError, IndexError, TypeError, json.JSONDecodeError):
        return None, "AI API returned an unexpected response format."

    return content, None


def tailor_resume(job_description: str, raw_resume: str, clean_jd: str, clean_resume: str, mode: str) -> dict:
    keywords = _top_keywords(clean_jd)
    prioritized_chunks = _prioritized_chunks(raw_resume, keywords)
    matched = _matched_keywords(keywords, clean_resume)
    missing = _missing_keywords(keywords, clean_resume)

    if mode == "manual":
        draft = _manual_draft(raw_resume, keywords, prioritized_chunks, missing)
        mode_label = "Manual mode"
        editing_notes = [
            "Keep every claim truthful and supported by the original resume.",
            "Move the most JD-relevant achievements higher in the document.",
            "Mirror the JD terminology naturally in summary, skills, and top bullets.",
        ]
    else:
        api_draft, api_error = _generate_api_draft(job_description, raw_resume, keywords, missing)
        draft = api_draft or _ai_draft(keywords, prioritized_chunks, missing, raw_resume)
        mode_label = "AI mode"
        editing_notes = [
            "Keep every claim truthful and supported by the original resume.",
            "Move the most JD-relevant achievements higher in the document.",
            "Mirror the JD terminology naturally in summary, skills, and top bullets.",
        ]
        if api_error:
            editing_notes.append(f"External AI host note: {api_error} Using the built-in local draft instead.")
        else:
            editing_notes.append("Draft generated through the configured external AI API host.")

    return {
        "mode": mode,
        "mode_label": mode_label,
        "priority_keywords": keywords,
        "matched_keywords": matched,
        "missing_keywords": missing,
        "reordered_highlights": prioritized_chunks,
        "tailored_resume": draft,
        "editing_notes": editing_notes,
    }
