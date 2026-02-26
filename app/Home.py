import streamlit as st
from app.core.config import load_config
from app.core.state import AppState
from app.core.utils import apply_minimal_css
from app.core.auth import maybe_basic_auth_gate

st.set_page_config(page_title="Recruiter Copilot", layout="wide")

cfg = load_config()
maybe_basic_auth_gate(cfg)
apply_minimal_css()

if "state" not in st.session_state:
    st.session_state["state"] = AppState()

state = st.session_state["state"]
status = "Ready" if state.classified else "No uploads yet"

st.markdown(
    f"""
    <div style="padding:22px;border:1px solid #eee;border-radius:22px;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:16px;">
        <div>
          <div style="font-size:30px;font-weight:900;letter-spacing:-0.4px;">Recruiter Copilot</div>
          <div style="color:#444;margin-top:6px;font-size:14px;">
            Upload resumes, select a candidate, and chat with evidence.
          </div>
        </div>
        <div style="padding:10px 14px;border:1px solid #eee;border-radius:16px;background:#fff;">
          <div style="font-size:12px;color:#666;">Status</div>
          <div style="font-size:14px;font-weight:700;">{status}</div>
        </div>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")
left, right = st.columns([0.62, 0.38], gap="large")

with left:
    st.markdown("### Start here")
    st.markdown(
        """
        <div style="border:1px solid #eee;border-radius:20px;padding:16px;">
          <div style="font-weight:800;font-size:16px;">Your flow</div>
          <div style="margin-top:10px;display:grid;gap:10px;">
            <div style="padding:12px;border:1px solid #f0f0f0;border-radius:16px;">
              <b>1) Upload & Classify</b><br/>
              <span style="color:#555;">Only resumes are indexed.</span>
            </div>
            <div style="padding:12px;border:1px solid #f0f0f0;border-radius:16px;">
              <b>2) Candidate Vault</b><br/>
              <span style="color:#555;">Index resumes and select exactly one candidate.</span>
            </div>
            <div style="padding:12px;border:1px solid #f0f0f0;border-radius:16px;">
              <b>3) Candidate Card</b><br/>
              <span style="color:#555;">Generate recruiter brief + interview kit.</span>
            </div>
            <div style="padding:12px;border:1px solid #f0f0f0;border-radius:16px;">
              <b>4) Truth-Locked Chat</b><br/>
              <span style="color:#555;">Ask questions grounded in the selected resume.</span>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.write("")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        if st.button("Upload", use_container_width=True, type="primary"):
            st.switch_page("pages/1_Upload_and_Classify.py")
    with c2:
        if st.button("Vault", use_container_width=True):
            st.switch_page("pages/2_Candidate_Vault.py")
    with c3:
        if st.button("Card", use_container_width=True):
            st.switch_page("pages/3_Candidate_Card.py")
    with c4:
        if st.button("Chat", use_container_width=True):
            st.switch_page("pages/4_Truth_Locked_Chat.py")

with right:
    st.markdown("### Session snapshot")
    resumes_count = len([c for c in state.classified if c.label == "resume"])
    not_count = len([c for c in state.classified if c.label == "not_resume"])
    un_count = len([c for c in state.classified if c.label == "uncertain"])

    st.markdown(
        f"""
        <div style="border:1px solid #eee;border-radius:20px;padding:16px;">
          <div style="display:flex;justify-content:space-between;align-items:center;">
            <div style="font-weight:800;">Documents</div>
            <div style="color:#666;font-size:12px;">This session</div>
          </div>
          <div style="margin-top:12px;display:grid;gap:10px;">
            <div style="padding:12px;border:1px solid #f2f2f2;border-radius:16px;">
              <div style="color:#666;font-size:12px;">Resumes</div>
              <div style="font-size:18px;font-weight:900;">{resumes_count}</div>
            </div>
            <div style="padding:12px;border:1px solid #f2f2f2;border-radius:16px;">
              <div style="color:#666;font-size:12px;">Not a resume</div>
              <div style="font-size:18px;font-weight:900;">{not_count}</div>
            </div>
            <div style="padding:12px;border:1px solid #f2f2f2;border-radius:16px;">
              <div style="color:#666;font-size:12px;">Uncertain</div>
              <div style="font-size:18px;font-weight:900;">{un_count}</div>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )