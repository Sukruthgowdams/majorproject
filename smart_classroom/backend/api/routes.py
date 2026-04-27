"""
FastAPI routes for Smart Classroom Management System.
"""

from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
import uuid

from backend.models.schemas import (
    MaterialUpload,
    NoteRequest,
    QuestionRequest,
    QuizRequest,
    ShortAnswerEvalRequest,
    FullQuizEvalRequest,
    EngagementEvent,
    AgentResponse,
    NoteResponse,
    QuestionAnswer,
    Quiz,
    SessionSummary
)
from backend.config.settings import settings
from backend.agents.orchestrator import get_orchestrator
from backend.agents.note_agent import get_note_agent
from backend.agents.doubt_agent import get_doubt_agent
from backend.agents.quiz_agent import get_quiz_agent
from backend.agents.summary_agent import get_summary_agent
from backend.agents.engagement_agent import get_engagement_agent
from backend.utils.sqlite_client import get_supabase_client

router = APIRouter()


# Authentication dependency
def verify_token(x_api_token: Optional[str] = Header(None, alias="x-api-token")):
    """Verify API token (optional in development mode)."""
    print(f"verify_token called: environment={settings.environment}, token={x_api_token}")
    
    # Skip authentication in development mode
    if settings.environment == "development":
        print("Development mode - bypassing auth")
        return "dev-mode"
    
    # Require token in production
    if not x_api_token or x_api_token != settings.api_token:
        raise HTTPException(status_code=401, detail="Invalid or missing API token")
    return x_api_token

@router.post("/upload_material", response_model=dict)
async def upload_material(
    material: MaterialUpload,
    token: str = Depends(verify_token)
):
    """
    Upload course material for processing.
    
    Args:
        material: Material data including title and content
        
    Returns:
        Upload confirmation with material ID
    """
    try:
        material_id = str(uuid.uuid4())
        
        # In a real system, you'd save this to storage
        # For now, we'll just return the ID
        
        return {
            "success": True,
            "material_id": material_id,
            "title": material.title,
            "message": "Material uploaded successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate_notes", response_model=dict)
async def generate_notes(
    request: NoteRequest,
    token: str = Depends(verify_token)
):
    """
    Generate structured notes from content.
    
    Args:
        request: Note generation parameters
        
    Returns:
        Generated notes
    """
    try:
        note_agent = get_note_agent()
        
        input_data = {
            "content": request.content,
            "style": request.style,
            "material_id": request.material_id
        }
        
        result = note_agent.handle(input_data)
        
        if not result.get("success", False):
            raise HTTPException(status_code=500, detail=result.get("error", "Note generation failed"))
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask_ai", response_model=dict)
async def ask_ai(
    request: QuestionRequest,
    token: str = Depends(verify_token)
):
    """
    Ask a question to the AI assistant (RAG-based).
    
    Args:
        request: Question and optional context
        
    Returns:
        Answer with sources
    """
    try:
        doubt_agent = get_doubt_agent()
        
        input_data = {
            "question": request.question,
            "context": request.context,
            "session_id": request.session_id,
            "student_id": "default_student"  # In real app, get from auth
        }
        
        result = doubt_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        print(f"ERROR in ask_ai endpoint: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate_quiz", response_model=dict)
async def generate_quiz(
    request: QuizRequest,
    token: str = Depends(verify_token)
):
    """
    Generate a quiz/assessment.
    
    Args:
        request: Quiz parameters
        
    Returns:
        Generated quiz
    """
    try:
        quiz_agent = get_quiz_agent()
        
        input_data = {
            "topic": request.topic,
            "num_questions": request.num_questions,
            "difficulty": request.difficulty,
            "question_types": request.question_types,
            "material_id": request.material_id
        }
        
        result = quiz_agent.handle(input_data)
        
        if not result.get("success", False):
            raise HTTPException(status_code=500, detail=result.get("error", "Quiz generation failed"))
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR in generate_quiz endpoint: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/track_engagement", response_model=dict)
async def track_engagement(
    event: EngagementEvent,
    token: str = Depends(verify_token)
):
    """
    Track a student engagement event.
    
    Args:
        event: Engagement event data
        
    Returns:
        Confirmation
    """
    try:
        engagement_agent = get_engagement_agent()
        
        input_data = {
            "action_type": "track",
            "student_id": event.student_id,
            "event_type": event.event_type,
            "session_id": event.session_id,
            "metadata": event.metadata
        }
        
        result = engagement_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary/{session_id}", response_model=dict)
async def get_summary(
    session_id: str,
    token: str = Depends(verify_token)
):
    """
    Get session summary.
    
    Args:
        session_id: Session identifier
        
    Returns:
        Session summary
    """
    try:
        # First try to get from database
        supabase = get_supabase_client()
        existing_summary = supabase.get_session_summary(session_id)
        
        if existing_summary:
            return {
                "success": True,
                "data": existing_summary,
                "source": "database"
            }
        
        # If not found, generate new summary
        summary_agent = get_summary_agent()
        
        input_data = {
            "session_id": session_id
        }
        
        result = summary_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/engagement/{student_id}", response_model=dict)
async def get_engagement(
    student_id: str,
    token: str = Depends(verify_token)
):
    """
    Get engagement analytics for a student.
    
    Args:
        student_id: Student identifier
        
    Returns:
        Engagement metrics and analysis
    """
    try:
        engagement_agent = get_engagement_agent()
        
        input_data = {
            "action_type": "analyze",
            "student_id": student_id
        }
        
        result = engagement_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/notes", response_model=dict)
async def list_notes(
    course_id: Optional[str] = None,
    limit: int = 50,
    token: str = Depends(verify_token)
):
    """
    List all notes, optionally filtered by course.
    
    Args:
        course_id: Optional course filter
        limit: Maximum number of notes to return
        
    Returns:
        List of notes
    """
    try:
        supabase = get_supabase_client()
        notes = supabase.list_notes(course_id=course_id, limit=limit)
        
        return {
            "success": True,
            "count": len(notes),
            "notes": notes
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/notes/{note_id}", response_model=dict)
async def delete_note(
    note_id: str,
    token: str = Depends(verify_token)
):
    """
    Delete a note by its ID.
    
    Args:
        note_id: Note identifier
        
    Returns:
        Deletion confirmation
    """
    try:
        supabase = get_supabase_client()
        result = supabase.delete_note(note_id)
        
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("error", "Note not found"))
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quizzes", response_model=dict)
async def list_quizzes(
    course_id: Optional[str] = None,
    limit: int = 50,
    token: str = Depends(verify_token)
):
    """
    List all quizzes/assignments.
    
    Args:
        course_id: Optional course filter
        limit: Maximum number to return
        
    Returns:
        List of quizzes
    """
    try:
        supabase = get_supabase_client()
        quizzes = supabase.list_assignments(course_id=course_id, limit=limit)
        
        return {
            "success": True,
            "count": len(quizzes),
            "quizzes": quizzes
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/evaluate_short_answer", response_model=dict)
async def evaluate_short_answer(
    request: ShortAnswerEvalRequest,
    token: str = Depends(verify_token)
):
    """
    Use AI to evaluate a student's short answer response.

    Args:
        request: The question, sample answer, and student answer

    Returns:
        AI evaluation with score, correctness, and feedback
    """
    try:
        from groq import Groq
        from backend.config.settings import settings
        import json as _json

        client = Groq(api_key=settings.groq_api_key)

        prompt = (
            "You are an expert teacher evaluating a student's answer.\n\n"
            f"**Question:** {request.question}\n\n"
            f"**Expected/Sample Answer:** {request.sample_answer}\n\n"
            f"**Student's Answer:** {request.student_answer}\n\n"
            "Evaluate the student's answer and respond with ONLY valid JSON in this exact format:\n"
            '{\n'
            '  "score": <number 0-100>,\n'
            '  "is_correct": <true if score >= 50 else false>,\n'
            '  "feedback": "<brief feedback explaining what was good and what was missing>"\n'
            '}\n\n'
            "Be fair but rigorous. Award partial credit for partially correct answers. "
            "Focus on conceptual correctness, not exact wording."
        )

        completion = client.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=512,
            top_p=1,
            stream=False,
        )

        response_text = completion.choices[0].message.content.strip()

        # Extract JSON from markdown code blocks if present
        if "```json" in response_text:
            start = response_text.find("```json") + 7
            end = response_text.find("```", start)
            response_text = response_text[start:end].strip()
        elif "```" in response_text:
            start = response_text.find("```") + 3
            end = response_text.find("```", start)
            response_text = response_text[start:end].strip()

        result = _json.loads(response_text)

        return {
            "success": True,
            "score": result.get("score", 0),
            "is_correct": result.get("is_correct", False),
            "feedback": result.get("feedback", "Could not evaluate.")
        }

    except Exception as e:
        print(f"ERROR in evaluate_short_answer: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "score": 0,
            "is_correct": False,
            "feedback": f"Evaluation failed: {str(e)}"
        }


@router.post("/evaluate_quiz", response_model=dict)
async def evaluate_quiz(
    request: FullQuizEvalRequest,
    token: str = Depends(verify_token)
):
    """
    Evaluate a full quiz submission using the Evaluation Agent.

    Args:
        request: Topic, list of questions (with correct answers & points), and student answers.

    Returns:
        Per-question feedback, total score, grade, strengths, and improvement areas.
    """
    try:
        from backend.agents.evaluation_agent import get_evaluation_agent
        agent = get_evaluation_agent()
        result = agent.evaluate(
            topic=request.topic,
            questions=request.questions,
            student_answers=request.student_answers,
        )
        return result
    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"success": False, "error": str(e)}


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Smart Classroom Management System",
        "version": "1.0.0"
    }

"""
FastAPI routes for Smart Classroom Management System.
"""

from fastapi import APIRouter, HTTPException, Header, Depends
from typing import Optional
import uuid

from backend.models.schemas import (
    MaterialUpload,
    NoteRequest,
    QuestionRequest,
    QuizRequest,
    EngagementEvent,
    AgentResponse,
    NoteResponse,
    QuestionAnswer,
    Quiz,
    SessionSummary
)
from backend.config.settings import settings
from backend.agents.orchestrator import get_orchestrator
from backend.agents.note_agent import get_note_agent
from backend.agents.doubt_agent import get_doubt_agent
from backend.agents.quiz_agent import get_quiz_agent
from backend.agents.summary_agent import get_summary_agent
from backend.agents.engagement_agent import get_engagement_agent
from backend.utils.sqlite_client import get_supabase_client

router = APIRouter()


# Authentication dependency
def verify_token(x_api_token: Optional[str] = Header(None, alias="x-api-token")):
    """Verify API token (optional in development mode)."""
    print(f"verify_token called: environment={settings.environment}, token={x_api_token}")
    
    # Skip authentication in development mode
    if settings.environment == "development":
        print("Development mode - bypassing auth")
        return "dev-mode"
    
    # Require token in production
    if not x_api_token or x_api_token != settings.api_token:
        raise HTTPException(status_code=401, detail="Invalid or missing API token")
    return x_api_token

@router.post("/upload_material", response_model=dict)
async def upload_material(
    material: MaterialUpload,
    token: str = Depends(verify_token)
):
    """
    Upload course material for processing.
    
    Args:
        material: Material data including title and content
        
    Returns:
        Upload confirmation with material ID
    """
    try:
        material_id = str(uuid.uuid4())
        
        # In a real system, you'd save this to storage
        # For now, we'll just return the ID
        
        return {
            "success": True,
            "material_id": material_id,
            "title": material.title,
            "message": "Material uploaded successfully"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate_notes", response_model=dict)
async def generate_notes(
    request: NoteRequest,
    token: str = Depends(verify_token)
):
    """
    Generate structured notes from content.
    
    Args:
        request: Note generation parameters
        
    Returns:
        Generated notes
    """
    try:
        note_agent = get_note_agent()
        
        input_data = {
            "content": request.content,
            "style": request.style,
            "material_id": request.material_id
        }
        
        result = note_agent.handle(input_data)
        
        if not result.get("success", False):
            raise HTTPException(status_code=500, detail=result.get("error", "Note generation failed"))
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ask_ai", response_model=dict)
async def ask_ai(
    request: QuestionRequest,
    token: str = Depends(verify_token)
):
    """
    Ask a question to the AI assistant (RAG-based).
    
    Args:
        request: Question and optional context
        
    Returns:
        Answer with sources
    """
    try:
        doubt_agent = get_doubt_agent()
        
        input_data = {
            "question": request.question,
            "context": request.context,
            "session_id": request.session_id,
            "student_id": "default_student"  # In real app, get from auth
        }
        
        result = doubt_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        print(f"ERROR in ask_ai endpoint: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/generate_quiz", response_model=dict)
async def generate_quiz(
    request: QuizRequest,
    token: str = Depends(verify_token)
):
    """
    Generate a quiz/assessment.
    
    Args:
        request: Quiz parameters
        
    Returns:
        Generated quiz
    """
    try:
        quiz_agent = get_quiz_agent()
        
        input_data = {
            "topic": request.topic,
            "num_questions": request.num_questions,
            "difficulty": request.difficulty,
            "question_types": request.question_types,
            "material_id": request.material_id
        }
        
        result = quiz_agent.handle(input_data)
        
        if not result.get("success", False):
            raise HTTPException(status_code=500, detail=result.get("error", "Quiz generation failed"))
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        print(f"ERROR in generate_quiz endpoint: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/track_engagement", response_model=dict)
async def track_engagement(
    event: EngagementEvent,
    token: str = Depends(verify_token)
):
    """
    Track a student engagement event.
    
    Args:
        event: Engagement event data
        
    Returns:
        Confirmation
    """
    try:
        engagement_agent = get_engagement_agent()
        
        input_data = {
            "action_type": "track",
            "student_id": event.student_id,
            "event_type": event.event_type,
            "session_id": event.session_id,
            "metadata": event.metadata
        }
        
        result = engagement_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/summary/{session_id}", response_model=dict)
async def get_summary(
    session_id: str,
    token: str = Depends(verify_token)
):
    """
    Get session summary.
    
    Args:
        session_id: Session identifier
        
    Returns:
        Session summary
    """
    try:
        # First try to get from database
        supabase = get_supabase_client()
        existing_summary = supabase.get_session_summary(session_id)
        
        if existing_summary:
            return {
                "success": True,
                "data": existing_summary,
                "source": "database"
            }
        
        # If not found, generate new summary
        summary_agent = get_summary_agent()
        
        input_data = {
            "session_id": session_id
        }
        
        result = summary_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/engagement/{student_id}", response_model=dict)
async def get_engagement(
    student_id: str,
    token: str = Depends(verify_token)
):
    """
    Get engagement analytics for a student.
    
    Args:
        student_id: Student identifier
        
    Returns:
        Engagement metrics and analysis
    """
    try:
        engagement_agent = get_engagement_agent()
        
        input_data = {
            "action_type": "analyze",
            "student_id": student_id
        }
        
        result = engagement_agent.handle(input_data)
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/notes", response_model=dict)
async def list_notes(
    course_id: Optional[str] = None,
    limit: int = 50,
    token: str = Depends(verify_token)
):
    """
    List all notes, optionally filtered by course.
    
    Args:
        course_id: Optional course filter
        limit: Maximum number of notes to return
        
    Returns:
        List of notes
    """
    try:
        supabase = get_supabase_client()
        notes = supabase.list_notes(course_id=course_id, limit=limit)
        
        return {
            "success": True,
            "count": len(notes),
            "notes": notes
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/notes/{note_id}", response_model=dict)
async def delete_note(
    note_id: str,
    token: str = Depends(verify_token)
):
    """
    Delete a note by its ID.
    
    Args:
        note_id: Note identifier
        
    Returns:
        Deletion confirmation
    """
    try:
        supabase = get_supabase_client()
        result = supabase.delete_note(note_id)
        
        if not result.get("success"):
            raise HTTPException(status_code=404, detail=result.get("error", "Note not found"))
        
        return result
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/quizzes", response_model=dict)
async def list_quizzes(
    course_id: Optional[str] = None,
    limit: int = 50,
    token: str = Depends(verify_token)
):
    """
    List all quizzes/assignments.
    
    Args:
        course_id: Optional course filter
        limit: Maximum number to return
        
    Returns:
        List of quizzes
    """
    try:
        supabase = get_supabase_client()
        quizzes = supabase.list_assignments(course_id=course_id, limit=limit)
        
        return {
            "success": True,
            "count": len(quizzes),
            "quizzes": quizzes
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Smart Classroom Management System",
        "version": "1.0.0"
    }
