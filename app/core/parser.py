from __future__ import annotations
from typing import Tuple
import io
from pypdf import PdfReader
from docx import Document

def extract_text(file_bytes: bytes, filename: str) -> Tuple[str, str]:
    name = filename.lower().strip()

    if name.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(file_bytes))
        parts = []
        for page in reader.pages:
            parts.append(page.extract_text() or "")
        return ("\n".join(parts).strip(), "pdf")

    if name.endswith(".docx"):
        doc = Document(io.BytesIO(file_bytes))
        parts = [p.text for p in doc.paragraphs]
        return ("\n".join(parts).strip(), "docx")

    try:
        return (file_bytes.decode("utf-8", errors="ignore").strip(), "txt")
    except Exception:
        return ("", "txt")