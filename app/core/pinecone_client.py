from __future__ import annotations
from dataclasses import dataclass
from typing import Any, Dict, List, Tuple
from pinecone import Pinecone

@dataclass
class RetrievedChunk:
    score: float
    text: str
    metadata: Dict[str, Any]

class PineconeStore:
    def __init__(self, api_key: str, index_name: str):
        self.pc = Pinecone(api_key=api_key)
        self.index = self.pc.Index(index_name)

    def upsert_chunks(self, vectors: List[Tuple[str, List[float], Dict[str, Any]]], namespace: str = "resumes"):
        payload = [{"id": vid, "values": emb, "metadata": meta} for vid, emb, meta in vectors]
        self.index.upsert(vectors=payload, namespace=namespace)

    # CENTRAL ENFORCEMENT: ONLY filtered query exists
    def query_selected_resume(
        self,
        embedding: List[float],
        selected_resume_id: str,
        top_k: int,
        namespace: str = "resumes",
    ) -> List[RetrievedChunk]:
        res = self.index.query(
            namespace=namespace,
            vector=embedding,
            top_k=top_k,
            include_metadata=True,
            include_values=False,
            filter={"resume_id": selected_resume_id},  # MUST
        )
        out: List[RetrievedChunk] = []
        for m in (res.matches or []):
            md = dict(m.metadata or {})
            out.append(
                RetrievedChunk(
                    score=float(m.score or 0.0),
                    text=str(md.get("text", "")),
                    metadata=md,
                )
            )
        return out