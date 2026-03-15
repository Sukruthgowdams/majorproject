"""
Pydantic models for structured outputs from LLM.
Ensures type safety and automatic validation.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field


class QuizQuestion(BaseModel):
    """Model for a single quiz question."""
    type: str = Field(description="Question type: mcq, fill_blank, or short_answer")
    question: str = Field(description="The question text")
    options: Optional[List[str]] = Field(default=None, description="Options for MCQ questions")
    correct_answer: str = Field(description="The correct answer")
    explanation: str = Field(description="Explanation of why this is correct")
    points: int = Field(default=1, description="Points for this question")


class QuizOutput(BaseModel):
    """Structured output for quiz generation."""
    questions: List[QuizQuestion] = Field(description="List of quiz questions")


class NoteSection(BaseModel):
    """Model for a note section."""
    heading: str = Field(description="Section heading")
    content: str = Field(description="Detailed content for this section")
    key_points: List[str] = Field(description="Key points in bullet format")


class NotesOutput(BaseModel):
    """Structured output for note generation."""
    title: str = Field(description="Clear, descriptive title for the notes")
    sections: List[NoteSection] = Field(description="List of note sections")
    summary: str = Field(description="Brief overall summary")
    key_takeaways: List[str] = Field(description="Main takeaways from the content")


class SessionSummaryOutput(BaseModel):
    """Structured output for session summary."""
    topics_covered: List[str] = Field(description="Topics discussed in the session")
    key_takeaways: List[str] = Field(description="Main learnings from the session")
    questions_asked: int = Field(description="Number of questions asked")
    engagement_level: str = Field(description="Overall engagement level: high, medium, or low")
    action_items: List[str] = Field(description="Follow-up actions or recommendations")
    highlights: str = Field(description="Brief narrative of session highlights")


class EngagementBreakdown(BaseModel):
    """Breakdown of engagement metrics."""
    questions_asked: int = Field(default=0)
    quizzes_taken: int = Field(default=0)
    notes_viewed: int = Field(default=0)


class EngagementAnalysisOutput(BaseModel):
    """Structured output for engagement analysis."""
    engagement_score: float = Field(description="Overall engagement score (0-100)")
    total_events: int = Field(description="Total number of engagement events")
    breakdown: EngagementBreakdown = Field(description="Breakdown by activity type")
    strengths: List[str] = Field(description="Student's engagement strengths")
    areas_for_improvement: List[str] = Field(description="Areas where student can improve")
    recommendations: List[str] = Field(description="Actionable recommendations")
