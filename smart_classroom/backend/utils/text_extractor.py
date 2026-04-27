"""
Text Extractor
==============
Extracts plain text from uploaded files so notes can be used by the
AI evaluation and quiz-generation agents.

Supported formats
-----------------
  PDF   → pypdf  (already in requirements)
  DOCX  → python-docx
  PPTX  → python-pptx
  TXT   → built-in
  Images → returns empty string (binary; no OCR dependency)
"""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional


def extract_text(file_path: str) -> str:
    """
    Extract text from a file and return as a plain string.
    Returns an empty string on failure or unsupported type.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    try:
        if suffix == ".pdf":
            return _extract_pdf(path)
        elif suffix in (".docx",):
            return _extract_docx(path)
        elif suffix in (".doc",):
            return _extract_doc_fallback(path)
        elif suffix in (".pptx",):
            return _extract_pptx(path)
        elif suffix in (".ppt",):
            return ""   # old binary PPT needs win32; skip
        elif suffix == ".txt":
            return path.read_text(encoding="utf-8", errors="ignore")
        else:
            return ""
    except Exception as e:
        print(f"[TextExtractor] Could not extract text from {file_path}: {e}")
        return ""


# ── PDF ────────────────────────────────────────────────────────────

def _extract_pdf(path: Path) -> str:
    from pypdf import PdfReader
    reader = PdfReader(str(path))
    parts  = []
    for page in reader.pages:
        t = page.extract_text()
        if t:
            parts.append(t)
    return "\n".join(parts)


# ── DOCX ───────────────────────────────────────────────────────────

def _extract_docx(path: Path) -> str:
    try:
        import docx  # python-docx
        doc  = docx.Document(str(path))
        return "\n".join(p.text for p in doc.paragraphs if p.text.strip())
    except ImportError:
        return ""


def _extract_doc_fallback(path: Path) -> str:
    """Old .doc – try antiword or return empty."""
    return ""


# ── PPTX ───────────────────────────────────────────────────────────

def _extract_pptx(path: Path) -> str:
    try:
        from pptx import Presentation  # python-pptx
        prs   = Presentation(str(path))
        parts = []
        for slide in prs.slides:
            for shape in slide.shapes:
                if hasattr(shape, "text") and shape.text.strip():
                    parts.append(shape.text)
        return "\n".join(parts)
    except ImportError:
        return ""
