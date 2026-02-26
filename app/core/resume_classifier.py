from __future__ import annotations
from dataclasses import dataclass
import re
from openai import OpenAI

@dataclass
class ResumeClassResult:
    label: str
    confidence: float
    rationale: str

RESUME_KEYWORDS = [
    "experience", "work experience", "employment", "professional experience",
    "education", "skills", "projects", "certifications",
    "linkedin", "portfolio", "github"
]

def heuristic_score(text: str) -> float:
    t = text.lower()
    hits = sum(1 for k in RESUME_KEYWORDS if k in t)

    date_hits = len(re.findall(r"\b(19|20)\d{2}\b", t))
    email_hits = 1 if re.search(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", t) else 0
    phone_hits = 1 if re.search(r"\+?\d[\d\s().-]{7,}\d", t) else 0
    bullet_hits = len(re.findall(r"(^|\n)\s*[-•]\s+", t))

    score = hits * 0.10 + min(date_hits, 8) * 0.03 + email_hits * 0.18 + phone_hits * 0.12 + min(bullet_hits, 20) * 0.01
    return min(score, 1.0)

def classify_resume_llm(client: OpenAI, model: str, prompt: str, text: str) -> ResumeClassResult:
    snippet = text[:9000]
    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": "You are a strict document classifier."},
            {"role": "user", "content": prompt.replace("{{DOCUMENT_TEXT}}", snippet)}
        ],
        response_format={"type": "json_object"},
    )

    content = resp.choices[0].message.content or "{}"
    import json
    data = json.loads(content)

    label = data.get("label", "uncertain")
    conf = float(data.get("confidence", 0.5))
    rationale = str(data.get("rationale", "")).strip()

    if label not in ("resume", "not_resume", "uncertain"):
        label = "uncertain"

    return ResumeClassResult(label=label, confidence=conf, rationale=rationale)

def classify_document(client: OpenAI, model: str, prompt: str, text: str) -> ResumeClassResult:
    if len(text.strip()) < 200:
        return ResumeClassResult("not_resume", 0.95, "Too little text to be a resume.")

    h = heuristic_score(text)
    llm = classify_resume_llm(client, model, prompt, text)

    if llm.label == "resume" and (h >= 0.35 or llm.confidence >= 0.85):
        return ResumeClassResult("resume", min(0.95, max(llm.confidence, h)), llm.rationale)

    if llm.label == "not_resume" and (h < 0.25 or llm.confidence >= 0.80):
        return ResumeClassResult("not_resume", min(0.95, max(llm.confidence, 1 - h)), llm.rationale)

    return ResumeClassResult(
        "uncertain",
        0.55,
        f"Mixed signals. Heuristic={h:.2f}. LLM={llm.label}/{llm.confidence:.2f}. {llm.rationale}"
    )