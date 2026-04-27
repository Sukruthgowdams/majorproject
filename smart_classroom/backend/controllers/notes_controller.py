"""
Notes Controller
================
Handles teacher file uploads, listing, deletion, and student access.

Endpoints
---------
POST   /teacher/upload-notes                   – upload a file (teacher)
GET    /teacher/notes                          – list teacher's notes
DELETE /teacher/notes/{note_id}                – delete a note (teacher)
GET    /student/notes                          – notes from assigned teacher (student)
GET    /notes/download/{note_id}               – protected file download (teacher or student)
"""

from __future__ import annotations

import os
import uuid
from pathlib import Path
from typing import Any, Dict

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.middleware.rbac import (
    get_current_user,
    require_teacher,
    require_student,
    RoleChecker,
)
from backend.utils.sqlite_client import get_supabase_client
from backend.utils.text_extractor import extract_text

notes_router = APIRouter(tags=["Notes"])

# ── Upload directory ────────────────────────────────────────────────
UPLOAD_DIR = Path(__file__).parent.parent.parent / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Allowed MIME / extension whitelist
ALLOWED_EXTENSIONS = {
    ".pdf", ".doc", ".docx", ".ppt", ".pptx",
    ".txt", ".png", ".jpg", ".jpeg", ".gif", ".webp",
    ".csv", ".xlsx", ".xls",
}

MAX_FILE_MB = 20


def _file_icon(file_type: str) -> str:
    icons = {
        ".pdf":  "📄", ".doc": "📝", ".docx": "📝",
        ".ppt":  "📊", ".pptx": "📊",
        ".txt":  "🗒️",
        ".png":  "🖼️", ".jpg": "🖼️", ".jpeg": "🖼️",
        ".gif":  "🖼️", ".webp": "🖼️",
        ".csv":  "📋", ".xlsx": "📋", ".xls": "📋",
    }
    return icons.get(file_type.lower(), "📁")


# ── POST /teacher/upload-notes ──────────────────────────────────────

@notes_router.post("/teacher/upload-notes")
async def upload_notes(
    file: UploadFile = File(...),
    title: str = Form(""),
    description: str = Form(""),
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """Upload a course-material file. Teacher only."""
    teacher_id = current_user.get("teacher_id") or current_user.get("id")

    # Validate extension
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"File type '{suffix}' is not supported. "
                   f"Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    # Read bytes
    content = await file.read()
    size_mb = len(content) / (1024 * 1024)
    if size_mb > MAX_FILE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f} MB). Maximum allowed: {MAX_FILE_MB} MB.",
        )

    # Build unique file name and save
    unique_name = f"{uuid.uuid4().hex}{suffix}"
    file_path   = UPLOAD_DIR / unique_name
    file_path.write_bytes(content)

    # Extract text for AI use
    extracted = extract_text(str(file_path))

    # Use original filename as title fallback
    note_title = title.strip() or Path(file.filename).stem.replace("_", " ").title()

    db     = get_supabase_client()
    result = db.save_uploaded_note(
        teacher_id    = teacher_id,
        title         = note_title,
        description   = description.strip(),
        file_name     = file.filename,
        file_path     = str(file_path),
        file_type     = suffix,
        file_size     = len(content),
        extracted_text= extracted,
    )

    if not result.get("success"):
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail=result.get("error", "Upload failed."))

    return {
        "success":  True,
        "message":  "File uploaded successfully.",
        "note_id":  result["note_id"],
        "title":    note_title,
        "file_type": suffix,
        "file_size": len(content),
        "icon":     _file_icon(suffix),
    }


# ── GET /teacher/notes ──────────────────────────────────────────────

@notes_router.get("/teacher/notes")
async def list_teacher_notes(
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """List all notes uploaded by the logged-in teacher."""
    teacher_id = current_user.get("teacher_id") or current_user.get("id")
    db    = get_supabase_client()
    notes = db.list_uploaded_notes_by_teacher(teacher_id)

    for n in notes:
        n["icon"]          = _file_icon(n.get("file_type", ""))
        n["file_size_kb"]  = round(n.get("file_size", 0) / 1024, 1)
        n.pop("file_path", None)          # never expose server paths
        n.pop("extracted_text", None)     # large; not needed in list

    return {"success": True, "count": len(notes), "notes": notes}


# ── DELETE /teacher/notes/{note_id} ────────────────────────────────

@notes_router.delete("/teacher/notes/{note_id}")
async def delete_note(
    note_id: str,
    current_user: Dict[str, Any] = Depends(require_teacher),
):
    """Delete a note and its file. Teacher only."""
    teacher_id = current_user.get("teacher_id") or current_user.get("id")
    db     = get_supabase_client()
    result = db.delete_uploaded_note(note_id, teacher_id)

    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))

    # Remove physical file
    fpath = Path(result.get("file_path", ""))
    if fpath.exists():
        fpath.unlink(missing_ok=True)

    return {"success": True, "message": "Note deleted."}


# ── GET /student/notes ──────────────────────────────────────────────

@notes_router.get("/student/notes")
async def student_notes(
    current_user: Dict[str, Any] = Depends(require_student),
):
    """Return notes uploaded by the student's assigned teacher."""
    teacher_id = current_user.get("teacher_id")
    if not teacher_id:
        return {"success": True, "count": 0, "notes": [],
                "message": "You are not assigned to a teacher yet."}

    db    = get_supabase_client()
    notes = db.list_uploaded_notes_for_student(teacher_id)

    for n in notes:
        n["icon"]         = _file_icon(n.get("file_type", ""))
        n["file_size_kb"] = round(n.get("file_size", 0) / 1024, 1)
        n.pop("file_path", None)
        n.pop("extracted_text", None)

    return {"success": True, "count": len(notes), "notes": notes}


# ── GET /notes/download/{note_id} ──────────────────────────────────

_any_role = RoleChecker(["teacher", "student", "admin"])

@notes_router.get("/notes/download/{note_id}")
async def download_note(
    note_id: str,
    current_user: Dict[str, Any] = Depends(_any_role),
):
    """
    Download a note file.
    - Teachers may download their own notes.
    - Students may download notes from their assigned teacher.
    - Admins may download any note.
    """
    db   = get_supabase_client()
    note = db.get_uploaded_note(note_id)

    if not note:
        raise HTTPException(status_code=404, detail="Note not found.")

    role = current_user["role"]

    # Access control
    if role == "teacher":
        teacher_id = current_user.get("teacher_id") or current_user.get("id")
        if note["teacher_id"] != teacher_id:
            raise HTTPException(status_code=403, detail="Access denied.")
    elif role == "student":
        if note["teacher_id"] != current_user.get("teacher_id"):
            raise HTTPException(status_code=403, detail="Access denied.")
    # admin → unrestricted

    fpath = Path(note["file_path"])
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="File not found on server.")

    return FileResponse(
        path         = str(fpath),
        filename     = note["file_name"],
        media_type   = "application/octet-stream",
    )
