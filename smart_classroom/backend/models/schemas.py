"""
Pydantic schemas for request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    ADMIN = "admin"


class UserStatus(str, Enum):
    ACTIVE = "active"
    DISABLED = "disabled"


class LoginRequest(BaseModel):
    email: str = Field(..., description="User email")
    password: str = Field(..., description="User password")
    role: UserRole = Field(..., description="Role to log in as")


class LoginResponse(BaseModel):
    success: bool
    token: Optional[str] = None
    user: Optional[Dict[str, Any]] = None
    message: str


class CreateUserRequest(BaseModel):
    name: str = Field(..., min_length=1, description="Full name")
    email: str = Field(..., description="Email address")
    password: str = Field(..., min_length=6, description="Password (min 6 chars)")
    role: UserRole = Field(..., description="User role")
    branch: Optional[str] = Field(None, description="Branch (students and teachers)")
    academic_year: Optional[str] = Field(None, description="Academic year (students only)")
    teacher_id: Optional[str] = Field(None, description="Assigned teacher's teacher_id (students only, e.g. TIT001)")


class UpdateUserRequest(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = Field(None, min_length=6)
    role: Optional[UserRole] = None
    status: Optional[UserStatus] = None
    srn_number: Optional[str] = None
    branch: Optional[str] = None
    academic_year: Optional[str] = None
    teacher_id: Optional[str] = None


class AgentAction(str, Enum):
    """Available agent actions."""
    GENERATE_NOTES = "generate_notes"
    ANSWER_QUESTION = "answer_question"
    GENERATE_QUIZ = "generate_quiz"
    GENERATE_SUMMARY = "generate_summary"
    TRACK_ENGAGEMENT = "track_engagement"


class MaterialUpload(BaseModel):
    """Schema for uploading course materials."""
    title: str = Field(..., description="Title of the material")
    content: str = Field(..., description="Content of the material")
    material_type: str = Field(default="text", description="Type: text, pdf, docx")
    course_id: Optional[str] = Field(None, description="Associated course ID")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)


class NoteRequest(BaseModel):
    """Schema for note generation request."""
    material_id: Optional[str] = Field(None, description="ID of uploaded material")
    content: Optional[str] = Field(None, description="Raw content to generate notes from")
    style: str = Field(default="structured", description="Note style: structured, bullet, detailed")
    include_summary: bool = Field(default=True, description="Include summary section")


class QuestionRequest(BaseModel):
    """Schema for AI question answering."""
    question: str = Field(..., description="Student's question")
    context: Optional[str] = Field(None, description="Additional context")
    session_id: Optional[str] = Field(None, description="Session ID for tracking")
    use_rag: bool = Field(default=True, description="Use RAG for answering")


class QuizRequest(BaseModel):
    """Schema for quiz generation."""
    topic: str = Field(..., description="Topic for quiz")
    num_questions: int = Field(default=5, ge=1, le=20, description="Number of questions")
    difficulty: str = Field(default="medium", description="Difficulty: easy, medium, hard")
    question_types: List[str] = Field(
        default=["mcq", "fill_blank", "short_answer"],
        description="Types of questions to include"
    )
    material_id: Optional[str] = Field(None, description="Base material ID")


class EngagementEvent(BaseModel):
    """Schema for engagement tracking."""
    student_id: str = Field(..., description="Student identifier")
    event_type: str = Field(..., description="Type: question_asked, quiz_taken, note_viewed, etc.")
    session_id: str = Field(..., description="Session identifier")
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    timestamp: Optional[datetime] = Field(default_factory=datetime.utcnow)


class AgentResponse(BaseModel):
    """Generic agent response schema."""
    success: bool = Field(..., description="Whether the operation succeeded")
    action: str = Field(..., description="Action performed")
    data: Dict[str, Any] = Field(..., description="Response data")
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score")
    sources: Optional[List[str]] = Field(None, description="Source references")
    error: Optional[str] = Field(None, description="Error message if failed")


class NoteResponse(BaseModel):
    """Response schema for generated notes."""
    note_id: str = Field(..., description="Unique note identifier")
    title: str = Field(..., description="Note title")
    sections: List[Dict[str, Any]] = Field(..., description="Note sections")
    summary: Optional[str] = Field(None, description="Overall summary")
    key_points: List[str] = Field(default_factory=list, description="Key takeaways")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class QuestionAnswer(BaseModel):
    """Response schema for answered questions."""
    question: str = Field(..., description="Original question")
    answer: str = Field(..., description="Generated answer")
    sources: List[str] = Field(default_factory=list, description="Source documents")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Answer confidence")
    related_topics: Optional[List[str]] = Field(None, description="Related topics")


class Quiz(BaseModel):
    """Schema for generated quiz."""
    quiz_id: str = Field(..., description="Unique quiz identifier")
    topic: str = Field(..., description="Quiz topic")
    questions: List[Dict[str, Any]] = Field(..., description="Quiz questions")
    total_points: int = Field(..., description="Total possible points")
    estimated_time: int = Field(..., description="Estimated time in minutes")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class SessionSummary(BaseModel):
    """Schema for session summary."""
    session_id: str = Field(..., description="Session identifier")
    topics_covered: List[str] = Field(..., description="Topics discussed")
    key_takeaways: List[str] = Field(..., description="Main points")
    questions_asked: int = Field(..., description="Number of questions")
    engagement_score: float = Field(..., ge=0.0, le=100.0, description="Engagement score")
    action_items: Optional[List[str]] = Field(None, description="Suggested actions")
    duration_minutes: Optional[int] = Field(None, description="Session duration")


class EngagementMetrics(BaseModel):
    """Schema for engagement analytics."""
    student_id: str = Field(..., description="Student identifier")
    total_events: int = Field(..., description="Total engagement events")
    questions_asked: int = Field(default=0)
    quizzes_taken: int = Field(default=0)
    notes_viewed: int = Field(default=0)
    engagement_score: float = Field(..., ge=0.0, le=100.0)
    last_active: datetime = Field(..., description="Last activity timestamp")
    strengths: Optional[List[str]] = Field(None)
    areas_for_improvement: Optional[List[str]] = Field(None)


class OrchestratorDecision(BaseModel):
    """Schema for orchestrator's routing decision."""
    action: AgentAction = Field(..., description="Chosen action")
    params: Dict[str, Any] = Field(..., description="Parameters for the action")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Decision confidence")
    reasoning: Optional[str] = Field(None, description="Reasoning for decision")


class ShortAnswerEvalRequest(BaseModel):
    """Schema for short-answer evaluation by the evaluation agent."""
    question: str = Field(..., description="The quiz question")
    sample_answer: str = Field(..., description="The expected / model answer")
    student_answer: str = Field(..., description="The student's submitted answer")


class FullQuizEvalRequest(BaseModel):
    """Schema for evaluating an entire quiz submission."""
    topic: str = Field(..., description="Quiz topic")
    questions: List[Dict[str, Any]] = Field(
        ..., description="List of question dicts with keys: question, correct_answer, points"
    )
    student_answers: List[str] = Field(..., description="Student answers in question order")


# ──────────────────────── Teacher Assignments ────────────────────────

class AssignmentType(str, Enum):
    MANUAL = "manual"
    QUIZ   = "quiz"


class TeacherAssignmentCreate(BaseModel):
    """
    Unified payload for creating an assignment (manual or quiz).
    teacher_id is always injected from the JWT — never from the body.
    """
    title: str            = Field(..., min_length=1, max_length=200)
    type: AssignmentType  = Field(default=AssignmentType.MANUAL)
    description: str      = Field(default="", description="Instructions (required for manual)")
    quiz_data: Optional[str]         = Field(None, description="JSON-serialised quiz questions (required for quiz)")
    notes_reference: Optional[str]   = Field(None, description="Note title / topic used for quiz generation")
    due_date: str         = Field(..., description="Due date YYYY-MM-DD")
    marks: int            = Field(default=0, ge=0, description="Total marks for this assignment")


class TeacherAssignment(BaseModel):
    """Response schema for a teacher assignment."""
    id: str
    teacher_id: str
    title: str
    type: str
    description: Optional[str] = None
    quiz_data: Optional[str]   = None
    notes_reference: Optional[str] = None
    due_date: str
    marks: int = 0
    created_at: str


# ──────────────────────── Submissions ────────────────────────

class SubmitAssignmentRequest(BaseModel):
    """Student submits a manual answer or quiz answers."""
    assignment_id: str  = Field(..., description="ID of the teacher_assignment being submitted")
    answer_text: str    = Field(default="", description="Free-text answer for manual assignments")
    quiz_answers: Optional[List[str]] = Field(
        None, description="Ordered list of student answers for quiz assignments"
    )


class SubmissionResult(BaseModel):
    """What the student (or teacher) sees after evaluation."""
    submission_id: str
    assignment_id: str
    assignment_title: str
    assignment_type: str
    marks_obtained: float
    max_marks: int
    percentage: float
    grade: str
    feedback: str
    status: str
    submitted_at: str
