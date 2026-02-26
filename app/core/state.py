from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any

@dataclass
class UploadedDoc:
    doc_id: str
    filename: str
    filetype: str
    text: str

@dataclass
class ClassifiedDoc:
    doc: UploadedDoc
    label: str  # resume | not_resume | uncertain
    confidence: float
    rationale: str

@dataclass
class Candidate:
    resume_id: str
    candidate_name: str
    raw_text: str
    metadata: Dict[str, Any] = field(default_factory=dict)

@dataclass
class AppState:
    uploaded: List[UploadedDoc] = field(default_factory=list)
    classified: List[ClassifiedDoc] = field(default_factory=list)
    candidates: Dict[str, Candidate] = field(default_factory=dict)
    selected_resume_id: Optional[str] = None
    chat: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)

def ensure_chat_bucket(state: AppState):
    if state.selected_resume_id and state.selected_resume_id not in state.chat:
        state.chat[state.selected_resume_id] = []