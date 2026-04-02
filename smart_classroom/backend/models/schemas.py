"""
Pydantic schemas for request/response validation.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from enum import Enum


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


class ShortAnswerEvalRequest(BaseModel):
    """Schema for AI-based short answer evaluation."""
    question: str = Field(..., description="The quiz question")
    sample_answer: str = Field(..., description="The expected/sample answer")
    student_answer: str = Field(..., description="The student's submitted answer")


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
