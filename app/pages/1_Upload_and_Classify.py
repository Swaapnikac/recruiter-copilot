import streamlit as st
from openai import OpenAI

from app.core.config import load_config
from app.core.state import UploadedDoc, ClassifiedDoc
from app.core.parser import extract_text
from app.core.resume_classifier import classify_document
from app.core.utils import new_id, clean_whitespace, apply_minimal_css

st.set_page_config(page_title="Upload & Classify", layout="wide")
apply_minimal_css()

cfg = load_config()
state = st.session_state["state"]
client = OpenAI(api_key=cfg.openai_api_key)

def read_prompt(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

CLASS_PROMPT = read_prompt("app/prompts/resume_classification.md")

st.markdown("## Upload & Classify")
st.caption("Uploads are extracted for classification. Only validated resumes can be indexed. Non-resumes are never indexed or used in answers.")

files = st.file_uploader(
    "Drag & drop PDF/DOCX/TXT",
    type=["pdf", "docx", "txt"],
    accept_multiple_files=True
)

colA, colB = st.columns([0.65, 0.35])
with colA:
    if files and st.button("Extract + Classify", type="primary"):
        for f in files:
            file_bytes = f.read()
            text, filetype = extract_text(file_bytes, f.name)
            text = clean_whitespace(text)

            doc = UploadedDoc(doc_id=new_id(), filename=f.name, filetype=filetype, text=text)
            state.uploaded.append(doc)

            res = classify_document(client, cfg.chat_model, CLASS_PROMPT, text)
            state.classified.append(ClassifiedDoc(doc=doc, label=res.label, confidence=res.confidence, rationale=res.rationale))

with colB:
    if st.button("Clear all uploads (session)"):
        state.uploaded.clear()
        state.classified.clear()
        state.candidates.clear()
        state.selected_resume_id = None
        state.chat.clear()
        st.success("Cleared session state.")

st.divider()

resumes = [c for c in state.classified if c.label == "resume"]
not_res = [c for c in state.classified if c.label == "not_resume"]
uncertain = [c for c in state.classified if c.label == "uncertain"]

c1, c2, c3 = st.columns(3)

with c1:
    st.markdown("### Resumes Added")
    if not resumes:
        st.write("—")
    for c in resumes:
        st.write(f"✅ **{c.doc.filename}**  \n_conf={c.confidence:.2f}_")

with c2:
    st.markdown("### Not a Resume")
    if not not_res:
        st.write("—")
    for c in not_res:
        st.write(f"⛔ **{c.doc.filename}**")
        st.caption("Not a resume (will not be indexed).")

with c3:
    st.markdown("### Uncertain (Manual Override)")
    if not uncertain:
        st.write("—")
    for c in uncertain:
        st.write(f"❓ **{c.doc.filename}**  \n_{c.rationale}_")
        key = f"override_{c.doc.doc_id}"
        choice = st.radio("Mark as:", ["Unchanged", "Mark as Resume", "Mark as Not a Resume"], key=key, horizontal=True)
        if choice == "Mark as Resume":
            c.label = "resume"
            c.confidence = max(c.confidence, 0.70)
        elif choice == "Mark as Not a Resume":
            c.label = "not_resume"
            c.confidence = max(c.confidence, 0.70)

st.divider()
st.markdown("### Next Step")
st.caption("Go to Candidate Vault to create candidate cards and index ONLY validated resumes into Pinecone.")
if st.button("Go to Candidate Vault →", type="primary"):
    st.switch_page("pages/2_Candidate_Vault.py")