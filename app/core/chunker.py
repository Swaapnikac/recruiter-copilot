from __future__ import annotations
from dataclasses import dataclass
from typing import List, Dict, Optional
import re

SECTION_HEADERS = [
    ("experience", ["experience", "work experience", "employment", "professional experience"]),
    ("education", ["education", "academic background"]),
    ("projects", ["projects", "personal projects", "academic projects"]),
    ("skills", ["skills", "technical skills", "core skills"]),
    ("summary", ["summary", "profile", "objective"]),
    ("certifications", ["certifications", "certificates"]),
]

@dataclass
class Chunk:
    text: str
    section: str
    company: Optional[str] = None
    role: Optional[str] = None
    date_range: Optional[str] = None

def detect_section(line: str) -> Optional[str]:
    l = re.sub(r"[^a-z ]", "", line.lower()).strip()
    for sec, aliases in SECTION_HEADERS:
        if any(l == a for a in aliases):
            return sec
    for sec, aliases in SECTION_HEADERS:
        if any(a in l and len(l) <= len(a) + 6 for a in aliases):
            return sec
    return None

def simple_entity_hints(block: str) -> Dict[str, Optional[str]]:
    date = None
    m = re.search(r"((19|20)\d{2}\s*[-–]\s*(present|current|(19|20)\d{2}))", block, re.I)
    if m:
        date = m.group(0).strip()

    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    role = lines[0][:80] if lines else None
    company = lines[1][:80] if len(lines) > 1 else None
    return {"role": role, "company": company, "date_range": date}

def chunk_resume(text: str, max_chars: int = 1200, overlap: int = 150) -> List[Chunk]:
    lines = text.splitlines()
    current_section = "other"
    buffer: List[str] = []
    chunks: List[Chunk] = []

    def flush():
        nonlocal buffer
        if not buffer:
            return
        block = "\n".join(buffer).strip()
        if not block:
            buffer = []
            return

        i = 0
        while i < len(block):
            piece = block[i:i + max_chars]
            hints = simple_entity_hints(piece)
            chunks.append(
                Chunk(
                    text=piece,
                    section=current_section,
                    company=hints.get("company"),
                    role=hints.get("role"),
                    date_range=hints.get("date_range"),
                )
            )
            i += max_chars - overlap

        buffer = []

    for ln in lines:
        sec = detect_section(ln)
        if sec:
            flush()
            current_section = sec
            continue
        buffer.append(ln)

    flush()
    return chunks