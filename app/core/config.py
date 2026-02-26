import os
from dataclasses import dataclass

@dataclass(frozen=True)
class AppConfig:
    openai_api_key: str
    pinecone_api_key: str
    pinecone_index_name: str
    pinecone_cloud: str
    pinecone_region: str
    embedding_model: str
    chat_model: str

    # Retrieval defaults (smarter: pull more context)
    top_k: int = 12
    min_score: float = 0.18

    basic_auth_enabled: str = "false"
    basic_auth_username: str = "admin"
    basic_auth_password: str = "change-me"

def load_config() -> AppConfig:
    def get(key: str, default: str = "") -> str:
        try:
            import streamlit as st
            if key in st.secrets:
                return str(st.secrets[key])
        except Exception:
            pass
        return os.getenv(key, default)

    return AppConfig(
        openai_api_key=get("OPENAI_API_KEY"),
        pinecone_api_key=get("PINECONE_API_KEY"),
        pinecone_index_name=get("PINECONE_INDEX_NAME", "recruiter-copilot-resumes"),
        pinecone_cloud=get("PINECONE_CLOUD", "aws"),
        pinecone_region=get("PINECONE_REGION", "us-east-1"),
        embedding_model=get("EMBEDDING_MODEL", "text-embedding-3-large"),
        chat_model=get("CHAT_MODEL", "gpt-4.1-mini"),
        basic_auth_enabled=get("BASIC_AUTH_ENABLED", "false"),
        basic_auth_username=get("BASIC_AUTH_USERNAME", "admin"),
        basic_auth_password=get("BASIC_AUTH_PASSWORD", "change-me"),
    )