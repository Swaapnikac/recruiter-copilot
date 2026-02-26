from openai import OpenAI
from app.core.chunker import chunk_resume
from app.core.embeddings import embed_texts
from app.core.pinecone_client import PineconeStore
from app.core.state import Candidate

def upsert_candidate_to_pinecone(client: OpenAI, store: PineconeStore, embedding_model: str, candidate: Candidate):
    chunks = chunk_resume(candidate.raw_text)

    texts = [ch.text for ch in chunks]
    embs = embed_texts(client, embedding_model, texts)

    vectors = []
    for i, (ch, emb) in enumerate(zip(chunks, embs)):
        chunk_id = f"{candidate.resume_id}::{ch.section}::{i:04d}"
        meta = {
            "resume_id": candidate.resume_id,
            "candidate_name": candidate.candidate_name,
            "section": ch.section,
            "company": ch.company or "",
            "role": ch.role or "",
            "date_range": ch.date_range or "",
            "chunk_id": chunk_id,
            "text": ch.text,  # evidence snippet source
        }
        vectors.append((chunk_id, emb, meta))

    store.upsert_chunks(vectors)