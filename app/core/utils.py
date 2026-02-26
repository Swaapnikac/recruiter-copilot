import uuid
import re
import streamlit as st

def new_id() -> str:
    return str(uuid.uuid4())

def clean_whitespace(s: str) -> str:
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = re.sub(r"[ \t]+", " ", s)
    s = re.sub(r"\n{3,}", "\n\n", s)
    return s.strip()

def extract_candidate_name_from_text(text: str) -> str:
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not lines:
        return ""
    first = lines[0]
    if 2 <= len(first) <= 50 and re.fullmatch(r"[A-Za-z .'-]+", first):
        if first.lower() not in ("resume", "curriculum vitae", "cv"):
            return first
    return ""

def apply_minimal_css():
    st.markdown(
        """
        <style>
          .block-container { padding-top: 1.2rem; }
          [data-testid="stSidebar"] { border-right: 1px solid #eee; }
          div[data-testid="stChatMessage"] { border: 1px solid #eee; border-radius: 14px; padding: 10px; }
        </style>
        """,
        unsafe_allow_html=True,
    )