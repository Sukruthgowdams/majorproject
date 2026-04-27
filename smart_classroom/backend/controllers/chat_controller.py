"""
AI Chat Controller — Context-Aware Edition
==========================================
Strict context-based answering:
  • If teacher notes / uploaded file contain relevant info → answer ONLY from context.
  • If no relevant context → prepend out-of-context warning, then answer generally.
  • Validation: LLM flags if notes appear outdated/inaccurate → shows warning.

Endpoints
---------
POST   /ai/chats                       – create new chat session
GET    /ai/chats                       – list student's chats
GET    /ai/chats/{chat_id}             – get chat + full message history
POST   /ai/chats/{chat_id}/message     – send message → AI responds
DELETE /ai/chats/{chat_id}             – delete chat + messages
POST   /ai/transcribe                  – transcribe audio → text (Groq Whisper)
"""

from __future__ import annotations

import io
import json
import re
from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from backend.config.settings import settings
from backend.middleware.rbac import require_student
from backend.utils.sqlite_client import get_supabase_client

chat_router = APIRouter(tags=["AI Chat"])

# ── LLM singleton ─────────────────────────────────────────────────────────────

_llm = None


def _get_llm():
    global _llm
    if _llm is None:
        from langchain_groq import ChatGroq
        _llm = ChatGroq(
            groq_api_key=settings.groq_api_key,
            model_name=settings.llm_model,
            temperature=0.4,   # lower temp for more consistent structured output
            max_tokens=1200,
        )
    return _llm


# ── Context builder ───────────────────────────────────────────────────────────

def _build_available_context(teacher_id: str, file_context: str) -> str:
    """
    Combine teacher uploaded notes + student file context into a single string.
    Returns "" when nothing is available.
    """
    parts: list[str] = []

    # Student-uploaded file takes highest priority
    if file_context and file_context.strip():
        parts.append("=== Uploaded Document (Student Provided) ===\n" + file_context.strip()[:4000])

    # Teacher notes from DB
    if teacher_id:
        try:
            db = get_supabase_client()
            notes = db.list_uploaded_notes_by_teacher(teacher_id)
            note_blocks = []
            for n in notes:
                text = (n.get("extracted_text") or "").strip()
                if text:
                    title = n.get("title") or "Note"
                    note_blocks.append(f"=== {title} ===\n{text[:1500]}")
                if len(note_blocks) >= 5:   # cap at 5 notes to keep prompt size sane
                    break
            if note_blocks:
                parts.append("=== Teacher Course Notes ===\n" + "\n\n".join(note_blocks))
        except Exception:
            pass  # silently skip if DB call fails

    return "\n\n".join(parts)[:6000]


# ── Stored-message parser (AI messages stored as JSON in DB) ──────────────────

def _parse_stored_ai(content: str) -> dict:
    """
    AI messages saved to DB are JSON: {"answer": ..., "context_used": ..., ...}
    Fall back to plain text for legacy / error messages.
    """
    try:
        data = json.loads(content)
        if "answer" in data:
            return data
    except Exception:
        pass
    return {
        "answer": content,
        "context_used": None,
        "confidence": None,
        "validation_warning": False,
        "validation_note": "",
    }


# ── Core AI generation ────────────────────────────────────────────────────────

_CONTEXT_SYSTEM = """\
You are a strict educational AI tutor for a Smart Classroom system.

=== AVAILABLE COURSE CONTEXT ===
{context}
=== END CONTEXT ===

RULES — follow them exactly:
1. Decide whether the COURSE CONTEXT above contains information relevant to the student's question.
2. If RELEVANT  → set context_used = true.  Answer ONLY using the provided context.
   Do NOT add outside facts. Confidence: "high" if clearly in notes, "medium" if partially.
3. If NOT RELEVANT → set context_used = false.
   Answer from general knowledge. Confidence: "medium" if confident, "low" if uncertain.
4. After drafting your answer, check: does anything in the notes seem factually outdated
   or potentially incorrect? If yes, set validation_warning = true and briefly describe
   the issue in validation_note. Otherwise leave validation_note as "".

CRITICAL: Respond with ONLY a valid JSON object — no prose, no markdown fences:
{{"context_used": true, "confidence": "high", "answer": "...", "validation_warning": false, "validation_note": ""}}"""

_GENERAL_SYSTEM = """\
You are a helpful educational AI tutor for a Smart Classroom system.
Answer the student's question using your general knowledge.
Be clear, concise, and pedagogically sound.
No course context is available for this question."""


def _extract_json(raw: str) -> dict | None:
    """Try several strategies to extract a JSON object from LLM output."""
    raw = raw.strip()

    # 1. Direct parse
    try:
        data = json.loads(raw)
        if "answer" in data:
            return data
    except Exception:
        pass

    # 2. Strip markdown fences
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE).strip()
    try:
        data = json.loads(cleaned)
        if "answer" in data:
            return data
    except Exception:
        pass

    # 3. Grab first {...} block
    m = re.search(r"\{[\s\S]*?\}", raw)
    if m:
        try:
            data = json.loads(m.group())
            if "answer" in data:
                return data
        except Exception:
            pass

    return None


def _build_history_messages(history: list[dict]) -> list:
    from langchain.schema import AIMessage, HumanMessage
    msgs = []
    for m in history[-8:]:
        if m["sender"] == "user":
            msgs.append(HumanMessage(content=m["content"]))
        else:
            ai_data = _parse_stored_ai(m["content"])
            msgs.append(AIMessage(content=ai_data["answer"]))
    return msgs


def _generate_ai_response(
    history: list[dict],
    user_message: str,
    file_context: str = "",
    teacher_id: str = "",
) -> dict:
    """
    Generate a context-aware AI response.

    Returns dict:
        response          – the display text
        context_used      – True / False / None (no info)
        confidence        – "high" / "medium" / "low"
        validation_warning – bool
        validation_note   – str
    """
    from langchain.schema import HumanMessage, SystemMessage

    llm = _get_llm()
    context = _build_available_context(teacher_id, file_context)

    # ── Path A: context is available → ask LLM to decide + answer ────────────
    if context:
        system = SystemMessage(content=_CONTEXT_SYSTEM.format(context=context))
        messages = [system] + _build_history_messages(history)
        messages.append(HumanMessage(content=user_message))

        try:
            raw = llm.invoke(messages).content.strip()
            parsed = _extract_json(raw)

            if parsed:
                answer = parsed.get("answer", "").strip()
                ctx_used = bool(parsed.get("context_used", False))
                confidence = parsed.get("confidence", "medium")
                val_warn = bool(parsed.get("validation_warning", False))
                val_note = parsed.get("validation_note", "").strip()

                if not answer:
                    raise ValueError("Empty answer in parsed JSON")

                return {
                    "response": answer,
                    "context_used": ctx_used,
                    "confidence": confidence,
                    "validation_warning": val_warn,
                    "validation_note": val_note,
                }
        except Exception:
            pass  # fall through to general-knowledge path

    # ── Path B: no context, or context path failed → general answer ───────────
    system = SystemMessage(content=_GENERAL_SYSTEM)
    messages = [system] + _build_history_messages(history)
    messages.append(HumanMessage(content=user_message))

    try:
        raw = llm.invoke(messages).content.strip()
    except Exception as exc:
        raw = f"I encountered an error generating a response: {exc}"

    return {
        "response": raw,
        "context_used": False,
        "confidence": "medium" if context else "medium",
        "validation_warning": False,
        "validation_note": "",
    }


# ── Schemas ───────────────────────────────────────────────────────────────────

class SendMessageRequest(BaseModel):
    content:      str
    file_context: str = ""   # text extracted from student-uploaded file


# ── POST /ai/chats ────────────────────────────────────────────────────────────

@chat_router.post("/ai/chats")
async def create_chat(
    current_user: Dict[str, Any] = Depends(require_student),
):
    """Create a new empty chat session."""
    db  = get_supabase_client()
    res = db.create_chat(current_user["id"])
    if not res.get("success"):
        raise HTTPException(status_code=500, detail=res.get("error"))
    return {"success": True, "chat_id": res["chat_id"]}


# ── GET /ai/chats ─────────────────────────────────────────────────────────────

@chat_router.get("/ai/chats")
async def list_chats(
    current_user: Dict[str, Any] = Depends(require_student),
):
    """List all chat sessions for the logged-in student."""
    db    = get_supabase_client()
    chats = db.list_student_chats(current_user["id"])
    return {"success": True, "count": len(chats), "chats": chats}


# ── GET /ai/chats/{chat_id} ───────────────────────────────────────────────────

@chat_router.get("/ai/chats/{chat_id}")
async def get_chat(
    chat_id: str,
    current_user: Dict[str, Any] = Depends(require_student),
):
    """Return a chat session with its full message history."""
    db   = get_supabase_client()
    chat = db.get_chat(chat_id)

    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")
    if chat["student_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    messages = db.get_chat_messages(chat_id)
    return {"success": True, "chat": chat, "messages": messages}


# ── POST /ai/chats/{chat_id}/message ─────────────────────────────────────────

@chat_router.post("/ai/chats/{chat_id}/message")
async def send_message(
    chat_id: str,
    body: SendMessageRequest,
    current_user: Dict[str, Any] = Depends(require_student),
):
    """
    Send a user message, generate a context-aware AI response,
    persist both messages, and return the AI reply with metadata.
    """
    db   = get_supabase_client()
    chat = db.get_chat(chat_id)

    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found.")
    if chat["student_id"] != current_user["id"]:
        raise HTTPException(status_code=403, detail="Access denied.")

    user_content = body.content.strip()
    if not user_content:
        raise HTTPException(status_code=422, detail="Message cannot be empty.")

    # Fetch history BEFORE saving the new user message
    history = db.get_chat_messages(chat_id, limit=20)

    # Save user message
    db.add_message(chat_id, "user", user_content)

    # Auto-set title from first message
    if not history and chat["title"] == "New Chat":
        db.update_chat_title(chat_id, user_content[:70])

    # Get student's assigned teacher ID for context retrieval
    teacher_id = current_user.get("teacher_id", "")

    # Generate context-aware AI response
    try:
        result = _generate_ai_response(
            history=history,
            user_message=user_content,
            file_context=body.file_context,
            teacher_id=teacher_id,
        )
    except Exception as exc:
        result = {
            "response": f"⚠️ I encountered an error: {exc}",
            "context_used": None,
            "confidence": None,
            "validation_warning": False,
            "validation_note": "",
        }

    ai_reply = result["response"]

    # Store AI message as JSON (includes metadata for frontend rendering)
    ai_stored = json.dumps({
        "answer": ai_reply,
        "context_used": result.get("context_used"),
        "confidence": result.get("confidence"),
        "validation_warning": result.get("validation_warning", False),
        "validation_note": result.get("validation_note", ""),
    }, ensure_ascii=False)

    db.add_message(chat_id, "ai", ai_stored)

    return {
        "success":            True,
        "response":           ai_reply,
        "context_used":       result.get("context_used"),
        "confidence":         result.get("confidence"),
        "validation_warning": result.get("validation_warning", False),
        "validation_note":    result.get("validation_note", ""),
        "chat_id":            chat_id,
    }


# ── DELETE /ai/chats/{chat_id} ────────────────────────────────────────────────

@chat_router.delete("/ai/chats/{chat_id}")
async def delete_chat(
    chat_id: str,
    current_user: Dict[str, Any] = Depends(require_student),
):
    """Delete a chat and all its messages."""
    db  = get_supabase_client()
    res = db.delete_chat(chat_id, current_user["id"])
    if not res.get("success"):
        raise HTTPException(status_code=404, detail=res.get("error"))
    return {"success": True, "message": "Chat deleted."}


# ── POST /ai/transcribe ───────────────────────────────────────────────────────

@chat_router.post("/ai/transcribe")
async def transcribe_audio(
    file: UploadFile = File(...),
    current_user: Dict[str, Any] = Depends(require_student),
):
    """
    Transcribe an audio recording using Groq Whisper.
    Returns the transcribed text.
    """
    audio_bytes = await file.read()
    if not audio_bytes:
        raise HTTPException(status_code=422, detail="Empty audio file.")

    try:
        from groq import Groq
        client = Groq(api_key=settings.groq_api_key)
        transcription = client.audio.transcriptions.create(
            file=(file.filename or "audio.wav", audio_bytes),
            model="whisper-large-v3-turbo",
            response_format="text",
        )
        text = transcription if isinstance(transcription, str) else transcription.text
        return {"success": True, "transcript": text.strip()}
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Transcription failed: {str(e)}"
        )
