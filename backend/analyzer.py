import os
import re
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))

import fitz

_CACHED_MODEL_NAME = None
_STOPWORDS = {
    "a", "an", "and", "or", "the", "to", "for", "in", "on", "of", "with", "by",
    "is", "are", "as", "at", "be", "from", "that", "this", "it", "your", "you",
    "we", "our", "will", "can", "must", "should", "have", "has", "had", "not",
    "into", "about", "over", "after", "before", "between", "across", "through",
    "experience", "years", "year", "role", "job", "work", "using", "strong",
}


def _resolve_model_name() -> str:
    global _CACHED_MODEL_NAME
    if _CACHED_MODEL_NAME:
        return _CACHED_MODEL_NAME

    preferred_names = [
        "models/gemini-2.0-flash",
        "models/gemini-1.5-flash-latest",
        "models/gemini-1.5-flash-8b-latest",
        "models/gemini-1.5-pro-latest",
    ]

    try:
        available = list(genai.list_models())
    except Exception as exc:
        raise RuntimeError(f"Could not list Gemini models: {exc}") from exc

    supported = []
    for model in available:
        methods = getattr(model, "supported_generation_methods", []) or []
        if "generateContent" in methods:
            supported.append(model.name)

    for preferred in preferred_names:
        if preferred in supported:
            _CACHED_MODEL_NAME = preferred
            return _CACHED_MODEL_NAME

    if supported:
        _CACHED_MODEL_NAME = supported[0]
        return _CACHED_MODEL_NAME

    raise RuntimeError("No Gemini model with generateContent support is available for this API key.")


def _tokenize(text: str) -> list[str]:
    return re.findall(r"[a-zA-Z][a-zA-Z0-9+.#-]{1,}", text.lower())


def _local_fallback_analysis(resume_text: str, job_description: str, reason: str) -> dict:
    resume_tokens = set(_tokenize(resume_text))
    jd_tokens = _tokenize(job_description)

    ranked_keywords = []
    seen = set()
    for token in jd_tokens:
        if token in _STOPWORDS or len(token) < 3:
            continue
        if token not in seen:
            seen.add(token)
            ranked_keywords.append(token)

    keywords = ranked_keywords[:25]
    matched = [kw for kw in keywords if kw in resume_tokens]
    gaps = [kw for kw in keywords if kw not in resume_tokens]

    coverage = len(matched) / max(1, len(keywords))
    ats_score = max(5, min(95, int(20 + coverage * 80)))

    suggestions = []
    if gaps:
        suggestions.append(f"Add evidence for key skills: {', '.join(gaps[:5])}.")
    suggestions.append("Tailor your summary and bullet points to match the job requirements.")
    suggestions.append("Quantify impact with metrics to improve ATS and recruiter readability.")

    summary = (
        f"Fallback ATS estimate generated because Gemini API is currently unavailable ({reason}). "
        f"Matched {len(matched)} of {len(keywords)} detected job keywords."
    )

    return {
        "ats_score": ats_score,
        "skill_gaps": gaps[:10],
        "suggestions": suggestions,
        "summary": summary,
    }


def _should_fallback(error_text: str) -> bool:
    lowered = error_text.lower()
    markers = ["429", "quota", "rate limit", "resource_exhausted", "timed out", "deadline exceeded"]
    return any(marker in lowered for marker in markers)


def _short_reason(error_text: str) -> str:
    lowered = error_text.lower()
    if "quota" in lowered or "429" in lowered:
        return "quota exceeded"
    if "rate" in lowered:
        return "rate limited"
    if "timed out" in lowered or "deadline exceeded" in lowered:
        return "request timeout"
    return "upstream model error"


def extract_text_from_pdf(file_bytes: bytes) -> str:
    doc = fitz.open(stream=file_bytes, filetype="pdf")
    text = ""
    for page in doc:
        text += page.get_text()
    return text

def analyze_resume(resume_text: str, job_description: str) -> dict:
    prompt = f"""
You are an expert ATS (Applicant Tracking System) and resume coach.

Analyze the resume below against the job description and return your response in this exact format:

ATS_SCORE: (a number from 0 to 100)

SKILL_GAPS:
- (list each missing skill on a new line)

SUGGESTIONS:
- (list each improvement suggestion on a new line)

SUMMARY:
(write 2-3 sentences summarizing the overall fit)

--- RESUME ---
{resume_text}

--- JOB DESCRIPTION ---
{job_description}
"""

    try:
        model = genai.GenerativeModel(_resolve_model_name())
        response = model.generate_content(prompt)
        result = response.text or ""
    except Exception as exc:
        error_text = str(exc)
        if _should_fallback(error_text):
            return _local_fallback_analysis(resume_text, job_description, _short_reason(error_text))
        raise RuntimeError(f"Model request failed: {_short_reason(error_text)}") from exc

    # Parse the response
    lines = result.strip().split("\n")

    ats_score = 0
    skill_gaps = []
    suggestions = []
    summary = ""

    current_section = None

    for line in lines:
        line = line.strip()
        normalized = line.replace("**", "")
        if normalized.startswith("ATS_SCORE:"):
            try:
                raw_score = normalized.replace("ATS_SCORE:", "").strip().replace("%", "")
                raw_score = raw_score.split("/")[0].strip()
                ats_score = int(raw_score)
            except Exception:
                ats_score = 0
        elif normalized.startswith("SKILL_GAPS:"):
            current_section = "gaps"
        elif normalized.startswith("SUGGESTIONS:"):
            current_section = "suggestions"
        elif normalized.startswith("SUMMARY:"):
            current_section = "summary"
        elif line.startswith("-") and current_section == "gaps":
            skill_gaps.append(line[1:].strip())
        elif line.startswith("-") and current_section == "suggestions":
            suggestions.append(line[1:].strip())
        elif current_section == "summary" and line:
            summary += line + " "

    return {
        "ats_score": ats_score,
        "skill_gaps": skill_gaps,
        "suggestions": suggestions,
        "summary": summary.strip()
    }
