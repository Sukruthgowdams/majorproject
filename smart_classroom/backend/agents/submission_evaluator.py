"""
Submission Evaluator
====================
Evaluates student submissions (manual or quiz) using:
  1. Stored correct answers (MCQ exact-match)
  2. Teacher-uploaded notes as primary ground-truth context
  3. LLM reasoning as fallback for subjective / web-knowledge questions

Returns marks_obtained (scaled to assignment total), per-question breakdown,
and natural-language feedback.
"""

from __future__ import annotations

import json
import re
from typing import Any, Dict, List, Optional

from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage

from backend.config.settings import settings


# ─────────────────────────────────────────────────────────────────────────────
# LLM singleton
# ─────────────────────────────────────────────────────────────────────────────

_llm: Optional[ChatGroq] = None

def _get_llm() -> ChatGroq:
    global _llm
    if _llm is None:
        _llm = ChatGroq(
            groq_api_key=settings.groq_api_key,
            model_name=settings.llm_model,
            temperature=0.2,          # low temp → deterministic grading
            max_tokens=2048,
        )
    return _llm


# ─────────────────────────────────────────────────────────────────────────────
# Notes context builder
# ─────────────────────────────────────────────────────────────────────────────

def _build_notes_context(notes: List[Dict[str, Any]], max_chars: int = 4000) -> str:
    """Concatenate notes content/summary into a single context string."""
    parts: List[str] = []
    budget = max_chars
    for n in notes:
        title   = n.get("title", "Untitled")
        content = n.get("content", "") or ""
        summary = n.get("summary", "") or ""
        kp_raw  = n.get("key_points", "[]") or "[]"
        try:
            key_points = json.loads(kp_raw) if isinstance(kp_raw, str) else kp_raw
        except Exception:
            key_points = []

        chunk = f"### {title}\n"
        if summary:
            chunk += f"Summary: {summary}\n"
        if key_points:
            chunk += "Key points: " + "; ".join(key_points[:5]) + "\n"
        if content:
            # content may be JSON-encoded dict; try to extract text
            try:
                c = json.loads(content)
                if isinstance(c, dict):
                    content = " ".join(str(v) for v in c.values())
                elif isinstance(c, list):
                    content = " ".join(str(x) for x in c)
            except Exception:
                pass
            chunk += content[:600] + "\n"

        if len(chunk) > budget:
            chunk = chunk[:budget]
            parts.append(chunk)
            break
        parts.append(chunk)
        budget -= len(chunk)
        if budget <= 0:
            break

    return "\n".join(parts).strip() or "No course notes available."


# ─────────────────────────────────────────────────────────────────────────────
# JSON extraction helper
# ─────────────────────────────────────────────────────────────────────────────

def _extract_json(text: str) -> str:
    """Strip markdown fences and return the first JSON object/array found."""
    text = text.strip()
    # remove ```json ... ``` fences
    text = re.sub(r"^```(?:json)?\s*", "", text, flags=re.MULTILINE)
    text = re.sub(r"\s*```$", "", text, flags=re.MULTILINE)
    # find first { ... } block
    m = re.search(r"\{.*\}", text, re.DOTALL)
    return m.group(0) if m else text


# ─────────────────────────────────────────────────────────────────────────────
# MANUAL assignment evaluation
# ─────────────────────────────────────────────────────────────────────────────

_MANUAL_SYSTEM = """You are a strict but fair academic evaluator for a Smart Classroom system.
Evaluate the student's written answer against the teacher's notes and assign marks.

Rules:
- Use the teacher notes as the PRIMARY source of truth.
- If the student's answer goes beyond the notes, use your general knowledge to verify
  correctness (treat your training data as a web-knowledge fallback).
- Be objective, detailed, and constructive.
- ALWAYS return valid JSON only — no extra text.
"""

_MANUAL_TEMPLATE = """Assignment: {title}
Total marks: {total_marks}

Teacher Notes (ground truth):
{notes_context}

Student's Answer:
{student_answer}

Evaluate the answer and return ONLY this JSON:
{{
  "marks_obtained": <float, 0 to {total_marks}>,
  "percentage": <float 0-100>,
  "grade": "<A/B/C/D/F>",
  "relevance_score": <0-10>,
  "completeness_score": <0-10>,
  "accuracy_score": <0-10>,
  "strengths": ["<point>", ...],
  "areas_for_improvement": ["<point>", ...],
  "feedback": "<3-5 sentence constructive feedback explaining the marks>",
  "notes_coverage": "<brief note on how well the answer reflects the teacher notes>"
}}"""


def evaluate_manual(
    title: str,
    student_answer: str,
    total_marks: int,
    notes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate a manual (open-ended) assignment submission."""
    notes_ctx = _build_notes_context(notes)
    prompt    = _MANUAL_TEMPLATE.format(
        title         = title,
        total_marks   = total_marks,
        notes_context = notes_ctx,
        student_answer= student_answer or "(no answer provided)",
    )

    llm = _get_llm()
    try:
        resp = llm.invoke([SystemMessage(content=_MANUAL_SYSTEM), HumanMessage(content=prompt)])
        raw  = _extract_json(resp.content)
        data = json.loads(raw)
        data["success"]    = True
        data["type"]       = "manual"
        data["max_marks"]  = total_marks
        # clamp marks
        data["marks_obtained"] = max(0.0, min(float(data.get("marks_obtained", 0)), total_marks))
        return data
    except json.JSONDecodeError as e:
        return {"success": False, "error": f"LLM returned invalid JSON: {e}",
                "marks_obtained": 0, "feedback": "Evaluation error – please retry."}
    except Exception as e:
        return {"success": False, "error": str(e),
                "marks_obtained": 0, "feedback": "Evaluation error – please retry."}


# ─────────────────────────────────────────────────────────────────────────────
# QUIZ evaluation
# ─────────────────────────────────────────────────────────────────────────────

_QUIZ_SYSTEM = """You are a strict academic evaluator.
Grade each quiz question. For MCQ/short answers with a clear correct answer, match exactly.
For subjective answers, use teacher notes as ground truth plus general knowledge as fallback.
ALWAYS return valid JSON only.
"""

_QUIZ_TEMPLATE = """Quiz title: {title}
Total assignment marks: {total_marks}
Teacher Notes (ground truth):
{notes_context}

Questions, correct answers, and student answers:
{qa_block}

Return ONLY this JSON:
{{
  "total_score": <int – raw points earned>,
  "max_raw_score": <int – total possible raw points>,
  "marks_obtained": <float – scaled to {total_marks}>,
  "percentage": <float 0-100>,
  "grade": "<A/B/C/D/F>",
  "questions": [
    {{
      "question_number": <int>,
      "question": "<text>",
      "student_answer": "<text>",
      "correct_answer": "<text>",
      "is_correct": <bool>,
      "score": <int>,
      "max_score": <int>,
      "feedback": "<one sentence>"
    }}
  ],
  "strengths": ["<point>", ...],
  "areas_for_improvement": ["<point>", ...],
  "overall_feedback": "<2-3 sentences>"
}}"""


def evaluate_quiz_submission(
    title: str,
    questions: List[Dict[str, Any]],
    student_answers: List[str],
    total_marks: int,
    notes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate a quiz submission.
    MCQ with clear correct_answer → handled by LLM exact-match logic.
    Subjective → notes context + LLM reasoning.
    Marks scaled to assignment total_marks.
    """
    if len(questions) != len(student_answers):
        return {"success": False, "error": "Answer count mismatch.",
                "marks_obtained": 0, "feedback": "Submission error."}

    notes_ctx = _build_notes_context(notes)

    qa_lines: List[str] = []
    max_raw = 0
    for i, (q, ans) in enumerate(zip(questions, student_answers), start=1):
        pts = int(q.get("points", 1))
        max_raw += pts
        options = q.get("options", [])
        opts_str = " | ".join(options) if options else "—"
        qa_lines.append(
            f"Q{i} [{pts}pt]: {q.get('question','')}\n"
            f"  Options: {opts_str}\n"
            f"  Correct : {q.get('correct_answer', q.get('answer', 'N/A'))}\n"
            f"  Student : {ans or '(blank)'}"
        )

    prompt = _QUIZ_TEMPLATE.format(
        title         = title,
        total_marks   = total_marks,
        notes_context = notes_ctx,
        qa_block      = "\n\n".join(qa_lines),
    )

    llm = _get_llm()
    try:
        resp = llm.invoke([SystemMessage(content=_QUIZ_SYSTEM), HumanMessage(content=prompt)])
        raw  = _extract_json(resp.content)
        data = json.loads(raw)
        data["success"]   = True
        data["type"]      = "quiz"
        data["max_marks"] = total_marks
        data["marks_obtained"] = max(0.0, min(float(data.get("marks_obtained", 0)), total_marks))
        return data
    except json.JSONDecodeError as e:
        return {"success": False, "error": f"LLM returned invalid JSON: {e}",
                "marks_obtained": 0, "feedback": "Evaluation error – please retry."}
    except Exception as e:
        return {"success": False, "error": str(e),
                "marks_obtained": 0, "feedback": "Evaluation error – please retry."}


# ─────────────────────────────────────────────────────────────────────────────
# Unified entry-point
# ─────────────────────────────────────────────────────────────────────────────

def evaluate_submission(
    assignment: Dict[str, Any],
    student_answer: str,
    quiz_answers_json: Optional[str],
    notes: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Dispatch to the correct evaluator based on assignment type.

    Args:
        assignment:        Full teacher_assignment row from DB.
        student_answer:    Free-text answer (manual) or empty string (quiz).
        quiz_answers_json: JSON list of student answers for quiz type.
        notes:             List of note rows from the DB (for context).

    Returns:
        Evaluation dict with marks_obtained, feedback, and type-specific details.
    """
    atype       = assignment.get("type", "manual")
    title       = assignment.get("title", "Assignment")
    total_marks = int(assignment.get("marks", 10) or 10)

    if atype == "quiz":
        raw_questions = assignment.get("quiz_data", "[]") or "[]"
        try:
            questions = json.loads(raw_questions) if isinstance(raw_questions, str) else raw_questions
        except Exception:
            questions = []

        try:
            student_answers = json.loads(quiz_answers_json) if quiz_answers_json else []
        except Exception:
            student_answers = []

        return evaluate_quiz_submission(title, questions, student_answers, total_marks, notes)
    else:
        return evaluate_manual(title, student_answer, total_marks, notes)
