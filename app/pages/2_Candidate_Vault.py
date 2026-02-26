import streamlit as st
from openai import OpenAI

from app.core.config import load_config
from app.core.state import Candidate
from app.core.pinecone_client import PineconeStore
from app.core.utils import new_id, extract_candidate_name_from_text, apply_minimal_css
from app.core.indexing import upsert_candidate_to_pinecone

st.set_page_config(page_title="Candidate Vault", layout="wide")
apply_minimal_css()

cfg = load_config()
state = st.session_state["state"]
client = OpenAI(api_key=cfg.openai_api_key)
store = PineconeStore(cfg.pinecone_api_key, cfg.pinecone_index_name)

st.markdown("## Candidate Vault")
st.caption("Index resumes and select exactly one candidate for chat.")

validated = [c for c in state.classified if c.label == "resume"]

# Build candidates from validated resumes
for c in validated:
    existing_rid = None
    for rid, cand in state.candidates.items():
        if cand.metadata.get("doc_id") == c.doc.doc_id:
            existing_rid = rid
            break

    if not existing_rid:
        rid = new_id()
        guessed_name = extract_candidate_name_from_text(c.doc.text) or c.doc.filename.rsplit(".", 1)[0][:60]
        state.candidates[rid] = Candidate(
            resume_id=rid,
            candidate_name=guessed_name,
            raw_text=c.doc.text,
            metadata={"doc_id": c.doc.doc_id, "filename": c.doc.filename, "indexed": False},
        )

# --- Top actions ---
top_left, top_right = st.columns([0.6, 0.4])
with top_left:
    q = st.text_input("Search candidates (name / keyword)", placeholder="e.g., python, data analyst, AWS")

with top_right:
    if st.button("Index ALL resumes", type="primary", use_container_width=True):
        cands = list(state.candidates.values())
        if not cands:
            st.warning("No validated resumes found. Upload & classify resumes first.")
        else:
            with st.spinner(f"Indexing {len(cands)} resumes…"):
                for cand in cands:
                    upsert_candidate_to_pinecone(
                        client=client,
                        store=store,
                        embedding_model=cfg.embedding_model,
                        candidate=cand,
                    )
                    cand.metadata["indexed"] = True
            st.success("All resumes indexed to Pinecone.")

st.write("")

# Filter candidates
cands = list(state.candidates.values())
if q.strip():
    qq = q.lower()
    cands = [c for c in cands if qq in c.candidate_name.lower() or qq in c.raw_text.lower()]

indexed_count = sum(1 for c in cands if c.metadata.get("indexed"))
st.caption(f"Showing {len(cands)} candidates • Indexed: {indexed_count}/{len(cands)}")

# Render cards
for cand in cands:
    with st.container(border=True):
        left, right = st.columns([0.7, 0.3])
        with left:
            st.markdown(f"### {cand.candidate_name}")
            st.caption(cand.metadata.get("filename", ""))
            st.caption("Indexed ✅" if cand.metadata.get("indexed") else "Not indexed yet")

        with right:
            if st.button("Select for Chat", key=f"sel_{cand.resume_id}", type="primary"):
                state.selected_resume_id = cand.resume_id
                st.success(f"Selected: {cand.candidate_name}")

            if st.button("Open Candidate Card", key=f"open_{cand.resume_id}"):
                st.session_state["open_card_id"] = cand.resume_id
                st.switch_page("pages/3_Candidate_Card.py")

        st.write("")
        if st.button("Index this resume", key=f"idx_{cand.resume_id}"):
            with st.spinner("Indexing…"):
                upsert_candidate_to_pinecone(
                    client=client,
                    store=store,
                    embedding_model=cfg.embedding_model,
                    candidate=cand,
                )
            cand.metadata["indexed"] = True
            st.success("Indexed this resume to Pinecone.")