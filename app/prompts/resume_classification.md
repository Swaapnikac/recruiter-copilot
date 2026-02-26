You must classify whether the document is a RESUME.

Return JSON with:
{
  "label": "resume" | "not_resume" | "uncertain",
  "confidence": 0.0-1.0,
  "rationale": "short reason"
}

Rules:
- "resume" only if it clearly describes a person's career background with sections like Experience/Education/Skills/Projects.
- "not_resume" if it's a paper, assignment, slide notes, article, invoice, statement, form, policy, or anything non-candidate.
- "uncertain" if ambiguous.

Document text:
{{DOCUMENT_TEXT}}