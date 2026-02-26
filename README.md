# Recruiter Copilot: Resume Vault + Truth-Locked Chat

A recruiter-ready Streamlit app that:
- Uploads PDF/DOCX/TXT
- Classifies documents (resume / not resume / uncertain)
- Indexes ONLY validated resumes into Pinecone
- Requires selecting exactly ONE candidate before chat
- Answers ONLY using evidence from selected resume (TruthLock)
- Web search is STRICTLY limited to weather questions

## Local setup
```bash
cd recruiter-copilot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
streamlit run app/Home.py