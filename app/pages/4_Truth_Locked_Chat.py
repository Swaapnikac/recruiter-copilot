import streamlit as st
from openai import OpenAI

from app.core.config import load_config
from app.core.pinecone_client import PineconeStore
from app.core.tool_router import ToolRouter
from app.core.state import ensure_chat_bucket
from app.core.weather_tool import is_weather_question
from app.core.utils import apply_minimal_css

st.set_page_config(page_title="Truth-Locked Chat", layout="wide")
apply_minimal_css()

cfg = load_config()
state = st.session_state["state"]

client = OpenAI(api_key=cfg.openai_api_key)
store = PineconeStore(cfg.pinecone_api_key, cfg.pinecone_index_name)
router = ToolRouter(client, cfg.chat_model, cfg.embedding_model, store)

def read_prompt(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        return f.read()

TRUTHLOCK_PROMPT = read_prompt("app/prompts/truthlock_verification.md")

st.markdown("## Truth-Locked Chat")

rid = state.selected_resume_id
if not rid or rid not in state.candidates:
    st.warning("Chat is disabled. Select exactly ONE resume in Candidate Vault.")
    if st.button("Go to Candidate Vault →", type="primary"):
        st.switch_page("pages/2_Candidate_Vault.py")
    st.stop()

cand = state.candidates[rid]

st.markdown(
    f"""
    <div style="padding:12px;border:1px solid #eee;border-radius:16px;">
      <b>Selected Candidate:</b> {cand.candidate_name}
      <span style="color:#666;"> • Resume-ID: {rid[:8]}…</span>
    </div>
    """,
    unsafe_allow_html=True,
)

ensure_chat_bucket(state)

# --- Better flow: quick actions ---
st.write("")
qa1, qa2, qa3, qa4 = st.columns(4)
quick_question = None
with qa1:
    if st.button("Quick: Summary", use_container_width=True):
        quick_question = "Give a concise summary of this candidate based only on the resume."
with qa2:
    if st.button("Quick: Experience", use_container_width=True):
        quick_question = "List the candidate’s roles and companies with dates, based only on the resume."
with qa3:
    if st.button("Quick: Skills", use_container_width=True):
        quick_question = "What skills are explicitly listed or clearly stated in the resume?"
with qa4:
    if st.button("Quick: Projects", use_container_width=True):
        quick_question = "List projects mentioned in the resume and what the candidate did."

# Sidebar: switch candidate
with st.sidebar:
    st.markdown("### Switch Candidate")
    options = [(c.resume_id, c.candidate_name) for c in state.candidates.values()]
    idx = [i for i, (k, _) in enumerate(options) if k == rid][0]
    selected = st.selectbox("Selected", options=options, index=idx, format_func=lambda x: x[1])
    if selected[0] != rid:
        state.selected_resume_id = selected[0]
        st.rerun()

    st.divider()
    st.caption("Web search is ONLY enabled for weather questions.")

# Render history (NO evidence shown)
for msg in state.chat[rid]:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Input: either quick question or chat input
q = quick_question or st.chat_input("Ask about the selected resume…")

if q:
    state.chat[rid].append({"role": "user", "content": q})
    with st.chat_message("user"):
        st.write(q)

    # Assistant block with thinking spinner
    with st.chat_message("assistant"):
        placeholder = st.empty()
        with st.spinner("Thinking…"):
            if is_weather_question(q):
                out = router.weather_web_search(q)
            else:
                out = router.answer_resume_question(
                    question=q,
                    selected_resume_id=rid,
                    top_k=cfg.top_k,
                    min_score=cfg.min_score,
                    truthlock_prompt=TRUTHLOCK_PROMPT,
                )
        placeholder.write(out.answer)

    state.chat[rid].append({"role": "assistant", "content": out.answer})