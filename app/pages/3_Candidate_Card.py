import streamlit as st
from openai import OpenAI

from app.core.config import load_config
from app.core.pinecone_client import PineconeStore
from app.core.tool_router import ToolRouter
from app.core.utils import apply_minimal_css

st.set_page_config(page_title="Candidate Card", layout="wide")
apply_minimal_css()

cfg = load_config()
state = st.session_state["state"]
client = OpenAI(api_key=cfg.openai_api_key)
store = PineconeStore(cfg.pinecone_api_key, cfg.pinecone_index_name)
router = ToolRouter(client, cfg.chat_model, cfg.embedding_model, store)

def read_prompt(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

BRIEF_PROMPT = read_prompt("app/prompts/recruiter_brief.md")
KIT_PROMPT = read_prompt("app/prompts/interview_kit.md")
TRUTHLOCK_PROMPT = read_prompt("app/prompts/truthlock_verification.md")

rid = st.session_state.get("open_card_id") or state.selected_resume_id

st.markdown("## Candidate Card")
if not rid or rid not in state.candidates:
    st.warning("No candidate opened. Go to Candidate Vault and open a candidate.")
    if st.button("Go to Candidate Vault →", type="primary"):
        st.switch_page("pages/2_Candidate_Vault.py")
    st.stop()

cand = state.candidates[rid]

st.markdown(f"### {cand.candidate_name}")
st.caption(cand.metadata.get("filename", ""))

with st.expander("Resume Preview (read-only)", expanded=False):
    st.text(cand.raw_text[:9000])

st.write("")
colA, colB, colC, colD = st.columns(4)

with colA:
    if st.button("Select for Chat", type="primary"):
        state.selected_resume_id = rid
        st.success("Selected for Truth-Locked Chat.")

with colB:
    if st.button("Generate Recruiter Brief"):
        with st.spinner("Generating…"):
            out = router.recruiter_brief(
                selected_resume_id=rid,
                query="recruiter brief: highlights, scope, impact, skills, leadership, risks, unknowns",
                top_k=cfg.top_k,
                min_score=cfg.min_score,
                brief_prompt=BRIEF_PROMPT,
                truthlock_prompt=TRUTHLOCK_PROMPT,
            )
        st.markdown("### Recruiter Brief")
        st.write(out.answer)

with colC:
    if st.button("Generate Interview Kit"):
        with st.spinner("Generating…"):
            out = router.interview_kit(
                selected_resume_id=rid,
                query="interview kit: questions tied to resume bullets, projects, metrics, collaboration, leadership",
                top_k=cfg.top_k,
                min_score=cfg.min_score,
                kit_prompt=KIT_PROMPT,
                truthlock_prompt=TRUTHLOCK_PROMPT,
            )
        st.markdown("### Interview Kit")
        st.write(out.answer)

with colD:
    if st.button("Go to Chat →"):
        state.selected_resume_id = rid
        st.switch_page("pages/4_Truth_Locked_Chat.py")