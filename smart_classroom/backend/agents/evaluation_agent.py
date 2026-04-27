"""
Evaluation Agent – grades student quiz answers, provides per-question feedback,
and returns an overall performance summary using the LLM.
"""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from backend.config.settings import settings
from backend.langchain.rag_chain import get_llm


# ──────────────────────────────────────────────────────────────────────────────
# Prompt
# ──────────────────────────────────────────────────────────────────────────────

_EVAL_SYSTEM = """You are an expert educational evaluator for a Smart Classroom system.
Your job is to assess a student's quiz answers and return structured JSON feedback.

Rules:
- Be fair, constructive, and encouraging.
- For each question give a score (0–points_available), a correctness flag, and brief feedback.
- Identify strengths and areas for improvement in the overall summary.
- Always return valid JSON matching the exact schema described in the user prompt.
"""

_EVAL_TEMPLATE = """Evaluate the following student quiz submission.

Topic: {topic}

Questions and Student Answers:
{qa_block}

Return ONLY a JSON object with this exact structure:
{{
  "total_score": <int>,
  "max_score": <int>,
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
      "feedback": "<brief, helpful feedback>"
    }}
  ],
  "strengths": ["<strength1>", ...],
  "areas_for_improvement": ["<area1>", ...],
  "overall_feedback": "<2-3 sentence encouraging summary>"
}}"""


# ──────────────────────────────────────────────────────────────────────────────
# Agent
# ──────────────────────────────────────────────────────────────────────────────

class EvaluationAgent:
    """Grades student answers for a given quiz and returns structured feedback."""

    def __init__(self):
        self.llm = get_llm()

    # ------------------------------------------------------------------
    def evaluate(
        self,
        topic: str,
        questions: List[Dict[str, Any]],
        student_answers: List[str],
    ) -> Dict[str, Any]:
        """
        Evaluate student answers against quiz questions.

        Args:
            topic:           Quiz topic (e.g. "Python Data Structures").
            questions:       List of question dicts from the quiz agent
                             (keys: question, correct_answer, points).
            student_answers: List of student answer strings, same order as questions.

        Returns:
            Evaluation dict with per-question feedback and overall summary.
        """
        if len(questions) != len(student_answers):
            return {
                "success": False,
                "error": "Number of answers does not match number of questions.",
            }

        qa_lines: List[str] = []
        max_score = 0
        for i, (q, ans) in enumerate(zip(questions, student_answers), start=1):
            pts = q.get("points", 1)
            max_score += pts
            qa_lines.append(
                f"Q{i} [{pts} pt(s)]: {q.get('question', '')}\n"
                f"  Correct answer : {q.get('correct_answer', 'N/A')}\n"
                f"  Student answer : {ans or '(no answer)'}"
            )

        prompt = _EVAL_TEMPLATE.format(
            topic=topic,
            qa_block="\n\n".join(qa_lines),
        )

        try:
            from langchain.schema import HumanMessage, SystemMessage

            response = self.llm.invoke(
                [SystemMessage(content=_EVAL_SYSTEM), HumanMessage(content=prompt)]
            )
            raw = response.content.strip()

            # Strip markdown fences if present
            if raw.startswith("```"):
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
            raw = raw.strip()

            result: Dict[str, Any] = json.loads(raw)
            result["success"] = True
            result["topic"] = topic
            return result

        except json.JSONDecodeError as exc:
            return {
                "success": False,
                "error": f"LLM returned invalid JSON: {exc}",
                "raw_response": raw if "raw" in dir() else "",
            }
        except Exception as exc:
            return {"success": False, "error": str(exc)}

    # ------------------------------------------------------------------
    def quick_grade(
        self,
        question: str,
        correct_answer: str,
        student_answer: str,
        points: int = 1,
    ) -> Dict[str, Any]:
        """Grade a single question and return brief feedback."""
        return self.evaluate(
            topic="Single Question",
            questions=[{"question": question, "correct_answer": correct_answer, "points": points}],
            student_answers=[student_answer],
        )


# ──────────────────────────────────────────────────────────────────────────────
# Singleton
# ──────────────────────────────────────────────────────────────────────────────

_evaluation_agent: Optional[EvaluationAgent] = None


def get_evaluation_agent() -> EvaluationAgent:
    """Return (and lazily initialise) the global EvaluationAgent instance."""
    global _evaluation_agent
    if _evaluation_agent is None:
        _evaluation_agent = EvaluationAgent()
    return _evaluation_agent
