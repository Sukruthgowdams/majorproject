"""
Supabase client for database operations.
Handles notes, engagement events, and assignments.

SQL Schema (run this in Supabase SQL Editor):

-- Notes table
CREATE TABLE IF NOT EXISTS notes (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    note_id VARCHAR(255) UNIQUE NOT NULL,
    title TEXT NOT NULL,
    content JSONB NOT NULL,
    sections JSONB,
    summary TEXT,
    key_points JSONB,
    material_id VARCHAR(255),
    course_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Engagement events table
CREATE TABLE IF NOT EXISTS engagement_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    student_id VARCHAR(255) NOT NULL,
    event_type VARCHAR(100) NOT NULL,
    session_id VARCHAR(255) NOT NULL,
    metadata JSONB,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Assignments/Quizzes table
CREATE TABLE IF NOT EXISTS assignments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    quiz_id VARCHAR(255) UNIQUE NOT NULL,
    topic TEXT NOT NULL,
    questions JSONB NOT NULL,
    total_points INTEGER,
    estimated_time INTEGER,
    difficulty VARCHAR(50),
    course_id VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Session summaries table
CREATE TABLE IF NOT EXISTS session_summaries (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id VARCHAR(255) UNIQUE NOT NULL,
    topics_covered JSONB,
    key_takeaways JSONB,
    questions_asked INTEGER DEFAULT 0,
    engagement_score FLOAT,
    action_items JSONB,
    duration_minutes INTEGER,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Create indexes
CREATE INDEX IF NOT EXISTS idx_notes_material_id ON notes(material_id);
CREATE INDEX IF NOT EXISTS idx_engagement_student_id ON engagement_events(student_id);
CREATE INDEX IF NOT EXISTS idx_engagement_session_id ON engagement_events(session_id);
CREATE INDEX IF NOT EXISTS idx_assignments_course_id ON assignments(course_id);
"""

from supabase import create_client, Client
from typing import List, Dict, Any, Optional
from datetime import datetime
import json
from backend.config.settings import settings


class SupabaseClient:
    """Client for interacting with Supabase database."""
    
    def __init__(self):
        """Initialize Supabase client."""
        # In development mode, allow operation without Supabase
        if settings.environment == "development" and (not settings.supabase_url or not settings.supabase_key):
            print("[WARN] Running in development mode without Supabase - data will not be persisted")
            self.client = None  # Mock client
            return
        
        if not settings.supabase_url or not settings.supabase_key:
            raise ValueError("Supabase credentials not configured")
        
        try:
            self.client: Client = create_client(
                settings.supabase_url,
                settings.supabase_key
            )
        except Exception as e:
            # In development, fall back to mock client on connection errors
            if settings.environment == "development":
                print(f"[WARN] Supabase connection failed in development mode: {e}")
                print("[WARN] Using mock client - data will not be persisted")
                self.client = None
            else:
                raise
    
    # ==================== NOTES OPERATIONS ====================
    
    def save_note(self, note_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Save a generated note to the database.
        
        Args:
            note_data: Dictionary containing note information
            
        Returns:
            Saved note data with ID
        """
        if self.client is None:
            return {"success": True, "message": "Mock mode - data not persisted"}
        try:
            response = self.client.table("notes").insert({
                "note_id": note_data.get("note_id"),
                "title": note_data.get("title"),
                "content": json.dumps(note_data.get("content", {})),
                "sections": json.dumps(note_data.get("sections", [])),
                "summary": note_data.get("summary"),
                "key_points": json.dumps(note_data.get("key_points", [])),
                "material_id": note_data.get("material_id"),
                "course_id": note_data.get("course_id"),
            }).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error saving note: {e}")
            return {"error": str(e)}
    
    def get_note(self, note_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a note by ID."""
        try:
            response = self.client.table("notes").select("*").eq("note_id", note_id).execute()
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error retrieving note: {e}")
            return None
    
    def list_notes(self, course_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """
        List notes, optionally filtered by course.
        
        Args:
            course_id: Optional course ID to filter by
            limit: Maximum number of notes to return
            
        Returns:
            List of note dictionaries
        """
        try:
            query = self.client.table("notes").select("*").order("created_at", desc=True).limit(limit)
            
            if course_id:
                query = query.eq("course_id", course_id)
            
            response = query.execute()
            return response.data if response.data else []
        except Exception as e:
            print(f"Error listing notes: {e}")
            return []
    
    # ==================== ENGAGEMENT OPERATIONS ====================
    
    def save_engagement_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Log an engagement event.
        
        Args:
            event_data: Event information (student_id, event_type, session_id, metadata)
            
        Returns:
            Saved event data
        """
        if self.client is None:
            return {"success": True, "message": "Mock mode - data not persisted"}
        try:
            response = self.client.table("engagement_events").insert({
                "student_id": event_data.get("student_id"),
                "event_type": event_data.get("event_type"),
                "session_id": event_data.get("session_id"),
                "metadata": json.dumps(event_data.get("metadata", {})),
                "timestamp": event_data.get("timestamp", datetime.utcnow().isoformat())
            }).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error saving engagement event: {e}")
            return {"error": str(e)}
    
    def get_student_engagement(self, student_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all engagement events for a student."""
        try:
            response = self.client.table("engagement_events")\
                .select("*")\
                .eq("student_id", student_id)\
                .order("timestamp", desc=True)\
                .limit(limit)\
                .execute()
            
            return response.data if response.data else []
        except Exception as e:
            print(f"Error retrieving engagement: {e}")
            return []
    
    def get_session_engagement(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all engagement events for a session."""
        try:
            response = self.client.table("engagement_events")\
                .select("*")\
                .eq("session_id", session_id)\
                .order("timestamp", desc=False)\
                .execute()
            
            return response.data if response.data else []
        except Exception as e:
            print(f"Error retrieving session engagement: {e}")
            return []
    
    # ==================== ASSIGNMENTS/QUIZZES OPERATIONS ====================
    
    def save_assignment(self, assignment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a generated quiz/assignment."""
        try:
            response = self.client.table("assignments").insert({
                "quiz_id": assignment_data.get("quiz_id"),
                "topic": assignment_data.get("topic"),
                "questions": json.dumps(assignment_data.get("questions", [])),
                "total_points": assignment_data.get("total_points"),
                "estimated_time": assignment_data.get("estimated_time"),
                "difficulty": assignment_data.get("difficulty"),
                "course_id": assignment_data.get("course_id"),
            }).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error saving assignment: {e}")
            return {"error": str(e)}
    
    def list_assignments(self, course_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List assignments/quizzes."""
        try:
            query = self.client.table("assignments").select("*").order("created_at", desc=True).limit(limit)
            
            if course_id:
                query = query.eq("course_id", course_id)
            
            response = query.execute()
            return response.data if response.data else []
        except Exception as e:
            print(f"Error listing assignments: {e}")
            return []
    
    # ==================== SESSION SUMMARY OPERATIONS ====================
    
    def save_session_summary(self, summary_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a session summary."""
        try:
            response = self.client.table("session_summaries").insert({
                "session_id": summary_data.get("session_id"),
                "topics_covered": json.dumps(summary_data.get("topics_covered", [])),
                "key_takeaways": json.dumps(summary_data.get("key_takeaways", [])),
                "questions_asked": summary_data.get("questions_asked", 0),
                "engagement_score": summary_data.get("engagement_score"),
                "action_items": json.dumps(summary_data.get("action_items", [])),
                "duration_minutes": summary_data.get("duration_minutes"),
            }).execute()
            
            return response.data[0] if response.data else {}
        except Exception as e:
            print(f"Error saving session summary: {e}")
            return {"error": str(e)}
    
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session summary."""
        try:
            response = self.client.table("session_summaries")\
                .select("*")\
                .eq("session_id", session_id)\
                .execute()
            
            return response.data[0] if response.data else None
        except Exception as e:
            print(f"Error retrieving session summary: {e}")
            return None


# Global client instance
_supabase_client: Optional[SupabaseClient] = None


def get_supabase_client() -> SupabaseClient:
    """Get or create the global Supabase client instance."""
    global _supabase_client
    
    if _supabase_client is None:
        _supabase_client = SupabaseClient()
    
    return _supabase_client
