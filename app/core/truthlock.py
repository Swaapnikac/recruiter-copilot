from __future__ import annotations
from dataclasses import dataclass
from typing import List
from openai import OpenAI

REFUSAL = "I can’t find that in the selected resume."

@dataclass
class TruthLockResult:
    ok: bool
    final_answer: str
    refused: bool
    reason: str

def truthlock_verify(client: OpenAI, model: str, prompt: str, question: str, draft: str, evidence: List[str]) -> TruthLockResult:
    ctx = "\n\n---\n\n".join(evidence[:12])

    resp = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[
            {"role": "system", "content": "You are TruthLock. Only allow claims supported by evidence."},
            {"role": "user", "content": prompt
             .replace("{{QUESTION}}", question)
             .replace("{{DRAFT_ANSWER}}", draft)
             .replace("{{EVIDENCE}}", ctx)}
        ],
        response_format={"type": "json_object"},
    )

    import json
    data = json.loads(resp.choices[0].message.content or "{}")

    status = data.get("status", "refuse")
    if status == "refuse":
        return TruthLockResult(ok=False, final_answer=REFUSAL, refused=True, reason=str(data.get("reason", "")))

    cleaned = str(data.get("clean_answer", "")).strip()
    if not cleaned:
        return TruthLockResult(ok=False, final_answer=REFUSAL, refused=True, reason="Empty after verification.")
    return TruthLockResult(ok=True, final_answer=cleaned, refused=False, reason="")