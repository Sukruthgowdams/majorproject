"""
SQLite database client for Smart Classroom Management System.
Drop-in replacement for Supabase client using local database.
"""

import sqlite3
import json
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
from backend.config.settings import settings


class SQLiteClient:
    """Client for interacting with local SQLite database."""
    
    def __init__(self):
        """Initialize SQLite client and create tables."""
        # Create database file in data directory
        db_path = settings.base_dir / "data" / "smart_classroom.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.db_path = str(db_path)
        self.client = None  # For compatibility
        
        # Initialize database schema
        self._init_database()
        print(f"SUCCESS: SQLite database initialized at {self.db_path}")
    
    def _init_database(self):
        """Create database tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Notes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS notes (
                id TEXT PRIMARY KEY,
                note_id TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                sections TEXT,
                summary TEXT,
                key_points TEXT,
                material_id TEXT,
                course_id TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Engagement events table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS engagement_events (
                id TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                session_id TEXT NOT NULL,
                metadata TEXT,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Assignments/Quizzes table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS assignments (
                id TEXT PRIMARY KEY,
                quiz_id TEXT UNIQUE NOT NULL,
                topic TEXT NOT NULL,
                questions TEXT NOT NULL,
                total_points INTEGER,
                estimated_time INTEGER,
                difficulty TEXT,
                course_id TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Session summaries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS session_summaries (
                id TEXT PRIMARY KEY,
                session_id TEXT UNIQUE NOT NULL,
                topics_covered TEXT,
                key_takeaways TEXT,
                questions_asked INTEGER DEFAULT 0,
                engagement_score REAL,
                action_items TEXT,
                duration_minutes INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Create indexes
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_notes_material_id ON notes(material_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_notes_course_id ON notes(course_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_engagement_student_id ON engagement_events(student_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_engagement_session_id ON engagement_events(session_id)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_assignments_course_id ON assignments(course_id)")
        
        conn.commit()
        conn.close()
    
    def _get_connection(self):
        """Get database connection."""
        return sqlite3.connect(self.db_path)
    
    # ==================== NOTES OPERATIONS ====================
    
    def save_note(self, note_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a generated note to the database."""
        try:
            import uuid
            conn = self._get_connection()
            cursor = conn.cursor()
            
            note_id = note_data.get("note_id", str(uuid.uuid4()))
            
            cursor.execute("""
                INSERT OR REPLACE INTO notes 
                (id, note_id, title, content, sections, summary, key_points, material_id, course_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()),
                note_id,
                note_data.get("title", ""),
                json.dumps(note_data.get("content", {})),
                json.dumps(note_data.get("sections", [])),
                note_data.get("summary", ""),
                json.dumps(note_data.get("key_points", [])),
                note_data.get("material_id"),
                note_data.get("course_id")
            ))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "note_id": note_id}
        except Exception as e:
            print(f"Error saving note: {e}")
            return {"error": str(e)}
    
    def get_note(self, note_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a note by ID."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM notes WHERE note_id = ?", (note_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"Error retrieving note: {e}")
            return None
    
    def list_notes(self, course_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List notes, optionally filtered by course."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if course_id:
                cursor.execute(
                    "SELECT * FROM notes WHERE course_id = ? ORDER BY created_at DESC LIMIT ?",
                    (course_id, limit)
                )
            else:
                cursor.execute("SELECT * FROM notes ORDER BY created_at DESC LIMIT ?", (limit,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error listing notes: {e}")
            return []
    
    def delete_note(self, note_id: str) -> Dict[str, Any]:
        """Delete a note by note_id."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM notes WHERE note_id = ?", (note_id,))
            deleted = cursor.rowcount
            conn.commit()
            conn.close()
            
            if deleted > 0:
                return {"success": True, "message": f"Note {note_id} deleted"}
            else:
                return {"success": False, "error": "Note not found"}
        except Exception as e:
            print(f"Error deleting note: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== ENGAGEMENT OPERATIONS ====================
    
    def save_engagement_event(self, event_data: Dict[str, Any]) -> Dict[str, Any]:
        """Log an engagement event."""
        try:
            import uuid
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT INTO engagement_events 
                (id, student_id, event_type, session_id, metadata, timestamp)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()),
                event_data.get("student_id"),
                event_data.get("event_type"),
                event_data.get("session_id"),
                json.dumps(event_data.get("metadata", {})),
                event_data.get("timestamp", datetime.utcnow().isoformat())
            ))
            
            conn.commit()
            conn.close()
            
            return {"success": True}
        except Exception as e:
            print(f"Error saving engagement event: {e}")
            return {"error": str(e)}
    
    def get_student_engagement(self, student_id: str, limit: int = 100) -> List[Dict[str, Any]]:
        """Get all engagement events for a student."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT * FROM engagement_events WHERE student_id = ? ORDER BY timestamp DESC LIMIT ?",
                (student_id, limit)
            )
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error retrieving engagement: {e}")
            return []
    
    def get_session_engagement(self, session_id: str) -> List[Dict[str, Any]]:
        """Get all engagement events for a session."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute(
                "SELECT * FROM engagement_events WHERE session_id = ? ORDER BY timestamp ASC",
                (session_id,)
            )
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error retrieving session engagement: {e}")
            return []
    
    # ==================== ASSIGNMENTS/QUIZZES OPERATIONS ====================
    
    def save_assignment(self, assignment_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a generated quiz/assignment."""
        try:
            import uuid
            conn = self._get_connection()
            cursor = conn.cursor()
            
            quiz_id = assignment_data.get("quiz_id", str(uuid.uuid4()))
            
            cursor.execute("""
                INSERT OR REPLACE INTO assignments 
                (id, quiz_id, topic, questions, total_points, estimated_time, difficulty, course_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()),
                quiz_id,
                assignment_data.get("topic"),
                json.dumps(assignment_data.get("questions", [])),
                assignment_data.get("total_points"),
                assignment_data.get("estimated_time"),
                assignment_data.get("difficulty"),
                assignment_data.get("course_id")
            ))
            
            conn.commit()
            conn.close()
            
            return {"success": True, "quiz_id": quiz_id}
        except Exception as e:
            print(f"Error saving assignment: {e}")
            return {"error": str(e)}
    
    def list_assignments(self, course_id: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """List assignments/quizzes."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            if course_id:
                cursor.execute(
                    "SELECT * FROM assignments WHERE course_id = ? ORDER BY created_at DESC LIMIT ?",
                    (course_id, limit)
                )
            else:
                cursor.execute("SELECT * FROM assignments ORDER BY created_at DESC LIMIT ?", (limit,))
            
            rows = cursor.fetchall()
            conn.close()
            
            return [dict(row) for row in rows]
        except Exception as e:
            print(f"Error listing assignments: {e}")
            return []
    
    # ==================== SESSION SUMMARY OPERATIONS ====================
    
    def save_session_summary(self, summary_data: Dict[str, Any]) -> Dict[str, Any]:
        """Save a session summary."""
        try:
            import uuid
            conn = self._get_connection()
            cursor = conn.cursor()
            
            cursor.execute("""
                INSERT OR REPLACE INTO session_summaries 
                (id, session_id, topics_covered, key_takeaways, questions_asked, 
                 engagement_score, action_items, duration_minutes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                str(uuid.uuid4()),
                summary_data.get("session_id"),
                json.dumps(summary_data.get("topics_covered", [])),
                json.dumps(summary_data.get("key_takeaways", [])),
                summary_data.get("questions_asked", 0),
                summary_data.get("engagement_score"),
                json.dumps(summary_data.get("action_items", [])),
                summary_data.get("duration_minutes")
            ))
            
            conn.commit()
            conn.close()
            
            return {"success": True}
        except Exception as e:
            print(f"Error saving session summary: {e}")
            return {"error": str(e)}
    
    def get_session_summary(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session summary."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute("SELECT * FROM session_summaries WHERE session_id = ?", (session_id,))
            row = cursor.fetchone()
            conn.close()
            
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"Error retrieving session summary: {e}")
            return None


# Global client instance
_sqlite_client: Optional[SQLiteClient] = None


def get_sqlite_client() -> SQLiteClient:
    """Get or create the global SQLite client instance."""
    global _sqlite_client
    
    if _sqlite_client is None:
        _sqlite_client = SQLiteClient()
    
    return _sqlite_client


# Alias for backward compatibility
get_supabase_client = get_sqlite_client
