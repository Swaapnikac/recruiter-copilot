from __future__ import annotations
from dataclasses import dataclass
from typing import List, Optional

from openai import OpenAI
from app.core.pinecone_client import PineconeStore, RetrievedChunk
from app.core.embeddings import embed_texts
from app.core.truthlock import truthlock_verify, REFUSAL
from app.core.weather_tool import is_weather_question, fetch_weather, WEATHER_BLOCK, extract_location

@dataclass
class ToolOutput:
    answer: str
    refused: bool = False

class ToolRouter:
    """
    Tools:
      1) Semantic Resume Search (Pinecone, filtered by resume_id centrally)
      2) Weather Web Search (STRICT)
      3) TruthLock Verifier
      4) Recruiter Brief Generator (calls 1 then 3)
      5) Interview Kit Builder (calls 1 then 3)
    """
    def __init__(self, client: OpenAI, chat_model: str, embedding_model: str, store: PineconeStore):
        self.client = client
        self.chat_model = chat_model
        self.embedding_model = embedding_model
        self.store = store

    def semantic_resume_search(self, query: str, selected_resume_id: str, top_k: int) -> List[RetrievedChunk]:
        emb = embed_texts(self.client, self.embedding_model, [query])[0]
        return self.store.query_selected_resume(emb, selected_resume_id=selected_resume_id, top_k=top_k)

    def truthlock(self, prompt: str, question: str, draft: str, evidence_texts: List[str]) -> str:
        res = truthlock_verify(self.client, self.chat_model, prompt, question, draft, evidence_texts)
        return res.final_answer

    def _draft_answer(self, question: str, evidence_texts: List[str]) -> str:
        ctx = "\n\n---\n\n".join(evidence_texts[:12])
        resp = self.client.chat.completions.create(
            model=self.chat_model,
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "Answer ONLY using the evidence. "
                        "Be concise but complete. "
                        f"If the answer is not explicitly in evidence, reply exactly: {REFUSAL}"
                    )
                },
                {"role": "user", "content": f"Question:\n{question}\n\nEvidence:\n{ctx}\n\nAnswer:"}
            ],
        )
        return (resp.choices[0].message.content or "").strip()

    def _retrieve_best_effort(self, question: str, selected_resume_id: str, top_k: int) -> List[RetrievedChunk]:
        """
        Smarter retrieval so we don't miss resume content:
        - pass1: original question
        - pass2: expanded query with resume section terms
        - pass3: larger top_k
        """
        # pass 1
        r1 = self.semantic_resume_search(question, selected_resume_id, top_k=top_k)
        if r1:
            return r1

        # pass 2 (query expansion)
        expanded = f"{question}\n\nFocus: experience education skills projects certifications contact links dates companies roles"
        r2 = self.semantic_resume_search(expanded, selected_resume_id, top_k=top_k)
        if r2:
            return r2

        # pass 3 (bigger top_k)
        big_k = max(top_k, 24)
        r3 = self.semantic_resume_search(expanded, selected_resume_id, top_k=big_k)
        return r3

    def answer_resume_question(
        self,
        question: str,
        selected_resume_id: Optional[str],
        top_k: int,
        min_score: float,
        truthlock_prompt: str,
    ) -> ToolOutput:
        if not selected_resume_id:
            return ToolOutput(answer="Select exactly one candidate to enable chat.", refused=True)

        retrieved = self._retrieve_best_effort(question, selected_resume_id, top_k=top_k)

        # If no matches at all
        if not retrieved:
            return ToolOutput(answer=REFUSAL, refused=True)

        # If matches exist but all are weak
        best = max([r.score for r in retrieved], default=0.0)
        if best < min_score:
            # still try to answer only if evidence exists; otherwise refuse
            evidence_texts = [r.text for r in retrieved if r.text.strip()]
            if not evidence_texts:
                return ToolOutput(answer=REFUSAL, refused=True)

        evidence_texts = [r.text for r in retrieved if r.text.strip()]
        draft = self._draft_answer(question, evidence_texts)
        final = self.truthlock(truthlock_prompt, question, draft, evidence_texts)

        refused = (final.strip() == REFUSAL)
        return ToolOutput(answer=final.strip(), refused=refused)

    # Weather (STRICT)
    def weather_web_search(self, question: str) -> ToolOutput:
        if not is_weather_question(question):
            return ToolOutput(answer=WEATHER_BLOCK, refused=True)
        loc = extract_location(question)
        w = fetch_weather(loc)
        return ToolOutput(answer=w.message, refused=not w.ok)

    # Brief
    def recruiter_brief(self, selected_resume_id: Optional[str], query: str, top_k: int, min_score: float,
                        brief_prompt: str, truthlock_prompt: str) -> ToolOutput:
        if not selected_resume_id:
            return ToolOutput(answer="Select exactly one candidate first.", refused=True)

        retrieved = self._retrieve_best_effort(query, selected_resume_id, top_k=top_k)
        if not retrieved:
            return ToolOutput(answer=REFUSAL, refused=True)

        ev = [r.text for r in retrieved if r.text.strip()]
        ctx = "\n\n---\n\n".join(ev[:16])

        draft = self.client.chat.completions.create(
            model=self.chat_model,
            temperature=0,
            messages=[
                {"role": "system", "content": "Generate a recruiter brief grounded ONLY in evidence. Be structured and complete."},
                {"role": "user", "content": brief_prompt.replace("{{EVIDENCE}}", ctx)}
            ],
        ).choices[0].message.content or ""

        final = self.truthlock(truthlock_prompt, "Generate recruiter brief.", draft, ev)
        refused = (final.strip() == REFUSAL)
        return ToolOutput(answer=final.strip(), refused=refused)

    # Interview kit
    def interview_kit(self, selected_resume_id: Optional[str], query: str, top_k: int, min_score: float,
                      kit_prompt: str, truthlock_prompt: str) -> ToolOutput:
        if not selected_resume_id:
            return ToolOutput(answer="Select exactly one candidate first.", refused=True)

        retrieved = self._retrieve_best_effort(query, selected_resume_id, top_k=top_k)
        if not retrieved:
            return ToolOutput(answer=REFUSAL, refused=True)

        ev = [r.text for r in retrieved if r.text.strip()]
        ctx = "\n\n---\n\n".join(ev[:16])

        draft = self.client.chat.completions.create(
            model=self.chat_model,
            temperature=0,
            messages=[
                {"role": "system", "content": "Generate an interview kit grounded ONLY in evidence. Be practical and complete."},
                {"role": "user", "content": kit_prompt.replace("{{EVIDENCE}}", ctx)}
            ],
        ).choices[0].message.content or ""

        final = self.truthlock(truthlock_prompt, "Generate interview kit.", draft, ev)
        refused = (final.strip() == REFUSAL)
        return ToolOutput(answer=final.strip(), refused=refused)