"""
SQLite database client for Smart Classroom Management System.
Drop-in replacement for Supabase client using local database.
"""

import sqlite3
import json
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
from backend.config.settings import settings


class SQLiteClient:
    """Client for interacting with local SQLite database."""
    
    def __init__(self):
        """Initialize SQLite client and create tables."""
        db_path = settings.base_dir / "data" / "smart_classroom.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        
        self.db_path = str(db_path)
        self.client = None
        
        self._init_database()
        print(f"SUCCESS: SQLite database initialized at {self.db_path}")
    
    def _init_database(self):
        """Create database tables if they don't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table for authentication and RBAC
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                password TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('student', 'teacher', 'admin')),
                status TEXT NOT NULL DEFAULT 'active' CHECK(status IN ('active', 'disabled')),
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users(email)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_role ON users(role)")
        
        # Migrate: add academic columns if they don't exist yet
        self._add_column_if_missing(cursor, "users", "srn_number", "TEXT")
        self._add_column_if_missing(cursor, "users", "branch", "TEXT")
        self._add_column_if_missing(cursor, "users", "academic_year", "TEXT")
        self._add_column_if_missing(cursor, "users", "teacher_id", "TEXT")
        
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_srn ON users(srn_number)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_branch ON users(branch)")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_users_teacher_id ON users(teacher_id)")
        
        # Teacher-uploaded notes (files)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS uploaded_notes (
                id TEXT PRIMARY KEY,
                teacher_id TEXT NOT NULL,
                title TEXT NOT NULL,
                description TEXT DEFAULT '',
                file_name TEXT NOT NULL,
                file_path TEXT NOT NULL,
                file_type TEXT NOT NULL,
                file_size INTEGER DEFAULT 0,
                extracted_text TEXT DEFAULT '',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_uploaded_notes_teacher "
            "ON uploaded_notes(teacher_id)"
        )

        # AI Chat sessions
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_chats (
                id         TEXT PRIMARY KEY,
                student_id TEXT NOT NULL,
                title      TEXT NOT NULL DEFAULT 'New Chat',
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_ai_chats_student ON ai_chats(student_id)"
        )

        # AI Chat messages
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS ai_messages (
                id         TEXT PRIMARY KEY,
                chat_id    TEXT NOT NULL,
                sender     TEXT NOT NULL,
                content    TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_ai_messages_chat ON ai_messages(chat_id)"
        )

        # AI-generated notes table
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
        
        # Assignments/Quizzes table (AI-generated quizzes)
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

        # Teacher-created assignments table (unified: manual + quiz)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS teacher_assignments (
                id TEXT PRIMARY KEY,
                teacher_id TEXT NOT NULL,
                title TEXT NOT NULL,
                type TEXT NOT NULL DEFAULT 'manual',
                description TEXT,
                quiz_data TEXT,
                notes_reference TEXT,
                due_date TEXT,
                marks INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_teacher_assignments_teacher_id "
            "ON teacher_assignments(teacher_id)"
        )
        # Live migration: add new columns if upgrading from older schema
        for col, col_type in [
            ("type",             "TEXT NOT NULL DEFAULT 'manual'"),
            ("quiz_data",        "TEXT"),
            ("notes_reference",  "TEXT"),
            ("marks",            "INTEGER DEFAULT 0"),
        ]:
            self._add_column_if_missing(cursor, "teacher_assignments", col, col_type)

        # Student submissions table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS submissions (
                id TEXT PRIMARY KEY,
                assignment_id TEXT NOT NULL,
                student_id TEXT NOT NULL,
                teacher_id TEXT NOT NULL,
                assignment_type TEXT NOT NULL DEFAULT 'manual',
                answer_text TEXT,
                quiz_answers TEXT,
                marks_obtained REAL DEFAULT 0,
                max_marks INTEGER DEFAULT 0,
                evaluation_feedback TEXT,
                status TEXT NOT NULL DEFAULT 'submitted',
                submitted_at TEXT DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(assignment_id, student_id)
            )
        """)
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_student ON submissions(student_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_assignment ON submissions(assignment_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_submissions_teacher ON submissions(teacher_id)"
        )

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
    
    @staticmethod
    def _add_column_if_missing(cursor, table: str, column: str, col_type: str):
        cursor.execute(f"PRAGMA table_info({table})")
        existing = {row[1] for row in cursor.fetchall()}
        if column not in existing:
            cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {col_type}")
    
    def _get_connection(self):
        """Get database connection."""
        return sqlite3.connect(self.db_path)
    
    # ==================== ID GENERATION ====================
    
    BRANCH_PREFIX = {
        "B.Tech AIML": "AI",
        "B.Tech CSSE": "CS",
        "B.Tech CSIT": "IT",
        "B.Tech ISE":  "IS",
    }
    
    TEACHER_PREFIX = {
        "B.Tech AIML": "TAI",
        "B.Tech CSSE": "TCS",
        "B.Tech CSIT": "TIT",
        "B.Tech ISE":  "TIS",
    }
    
    def _generate_next_id(self, prefix: str, column: str) -> str:
        """Atomically generate the next sequential ID for a given prefix and column."""
        conn = self._get_connection()
        conn.isolation_level = "EXCLUSIVE"
        cursor = conn.cursor()
        try:
            cursor.execute("BEGIN EXCLUSIVE")
            cursor.execute(
                f"SELECT {column} FROM users "
                f"WHERE {column} LIKE ? ORDER BY {column} DESC LIMIT 1",
                (f"{prefix}%",),
            )
            row = cursor.fetchone()
            
            if row and row[0]:
                numeric_part = int(row[0][len(prefix):])
                next_num = numeric_part + 1
            else:
                next_num = 1
            
            new_id = f"{prefix}{next_num:03d}"
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
        
        return new_id
    
    def generate_srn(self, branch: str) -> str:
        """Atomically generate the next student SRN for a given branch."""
        prefix = self.BRANCH_PREFIX.get(branch)
        if not prefix:
            raise ValueError(f"Unknown branch: {branch}")
        return self._generate_next_id(prefix, "srn_number")
    
    def generate_teacher_id(self, branch: str) -> str:
        """Atomically generate the next teacher ID for a given branch."""
        prefix = self.TEACHER_PREFIX.get(branch)
        if not prefix:
            raise ValueError(f"Unknown branch: {branch}")
        return self._generate_next_id(prefix, "teacher_id")
    
    # ==================== USER OPERATIONS ====================
    
    def seed_default_admin(self):
        """Create the default admin account if it doesn't exist."""
        import bcrypt
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute("SELECT id FROM users WHERE email = ?", ("admin@system.com",))
        if cursor.fetchone() is None:
            hashed = bcrypt.hashpw("admin123".encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
            cursor.execute(
                "INSERT INTO users (id, name, email, password, role, status) VALUES (?, ?, ?, ?, ?, ?)",
                (str(uuid.uuid4()), "Admin", "admin@system.com", hashed, "admin", "active")
            )
            conn.commit()
            print("[AUTH] Default admin account created: admin@system.com / admin123")
        else:
            print("[AUTH] Default admin account already exists.")
        
        conn.close()
    
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Retrieve a user by email."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM users WHERE email = ?", (email,))
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a user by ID (excludes password hash)."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT {self._USER_COLS} FROM users WHERE id = ?",
            (user_id,),
        )
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    _USER_COLS = "id, name, email, role, status, srn_number, branch, academic_year, teacher_id, created_at"
    
    def list_users(self, role: Optional[str] = None) -> List[Dict[str, Any]]:
        """List all users, optionally filtered by role. Never returns password hashes."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        if role:
            cursor.execute(
                f"SELECT {self._USER_COLS} FROM users WHERE role = ? ORDER BY created_at DESC",
                (role,),
            )
        else:
            cursor.execute(f"SELECT {self._USER_COLS} FROM users ORDER BY created_at DESC")
        
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def list_students(
        self,
        srn: Optional[str] = None,
        branch: Optional[str] = None,
        academic_year: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """List students with optional search/filter on SRN, branch, and academic year."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        query = f"SELECT {self._USER_COLS} FROM users WHERE role = 'student'"
        params: list = []
        
        if srn:
            query += " AND srn_number LIKE ?"
            params.append(f"%{srn}%")
        if branch:
            query += " AND branch = ?"
            params.append(branch)
        if academic_year:
            query += " AND academic_year = ?"
            params.append(academic_year)
        
        query += " ORDER BY name ASC"
        cursor.execute(query, params)
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def list_teachers_by_branch(self, branch: str) -> List[Dict[str, Any]]:
        """List teachers filtered by branch."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT {self._USER_COLS} FROM users WHERE role = 'teacher' AND branch = ? ORDER BY name ASC",
            (branch,),
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def list_students_by_teacher(self, teacher_id_value: str) -> List[Dict[str, Any]]:
        """List students assigned to a specific teacher (by teacher_id field value, e.g. 'TIT001')."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            f"SELECT {self._USER_COLS} FROM users WHERE role = 'student' AND teacher_id = ? ORDER BY name ASC",
            (teacher_id_value,),
        )
        rows = cursor.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def get_teacher_display(self, teacher_id_value: str) -> Optional[Dict[str, Any]]:
        """Get teacher name and ID for display (by teacher_id field, e.g. 'TIT001')."""
        conn = self._get_connection()
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id, name, email, teacher_id, branch FROM users WHERE teacher_id = ?",
            (teacher_id_value,),
        )
        row = cursor.fetchone()
        conn.close()
        return dict(row) if row else None
    
    def create_user(
        self,
        name: str,
        email: str,
        hashed_password: str,
        role: str,
        srn_number: Optional[str] = None,
        branch: Optional[str] = None,
        academic_year: Optional[str] = None,
        teacher_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a new user. Password must already be hashed."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            user_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO users (id, name, email, password, role, status, srn_number, branch, academic_year, teacher_id) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (user_id, name, email, hashed_password, role, "active", srn_number, branch, academic_year, teacher_id),
            )
            conn.commit()
            conn.close()
            return {"success": True, "user_id": user_id}
        except sqlite3.IntegrityError:
            return {"success": False, "error": "Email already exists"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def update_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update user fields."""
        allowed = {"name", "email", "role", "status", "password", "srn_number", "branch", "academic_year", "teacher_id"}
        fields = {k: v for k, v in updates.items() if k in allowed and v is not None}
        
        if not fields:
            return {"success": False, "error": "No valid fields to update"}
        
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            set_clause = ", ".join(f"{k} = ?" for k in fields)
            values = list(fields.values()) + [user_id]
            cursor.execute(f"UPDATE users SET {set_clause} WHERE id = ?", values)
            conn.commit()
            updated = cursor.rowcount
            conn.close()
            
            if updated > 0:
                return {"success": True, "message": "User updated"}
            return {"success": False, "error": "User not found"}
        except sqlite3.IntegrityError:
            return {"success": False, "error": "Email already exists"}
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    def delete_user(self, user_id: str) -> Dict[str, Any]:
        """Delete a user by ID."""
        conn = self._get_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
        deleted = cursor.rowcount
        conn.commit()
        conn.close()
        
        if deleted > 0:
            return {"success": True, "message": "User deleted"}
        return {"success": False, "error": "User not found"}
    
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

    # ==================== TEACHER ASSIGNMENTS ====================

    def create_teacher_assignment(
        self,
        teacher_id: str,
        title: str,
        assignment_type: str = "manual",
        description: str = "",
        quiz_data: Optional[str] = None,
        notes_reference: Optional[str] = None,
        due_date: str = "",
        marks: int = 0,
    ) -> Dict[str, Any]:
        """Create a teacher-authored assignment (manual or quiz)."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            new_id = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO teacher_assignments "
                "(id, teacher_id, title, type, description, quiz_data, notes_reference, due_date, marks) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (new_id, teacher_id, title, assignment_type,
                 description, quiz_data, notes_reference, due_date, marks),
            )
            conn.commit()
            conn.close()
            return {"success": True, "assignment_id": new_id}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_teacher_assignments(self, teacher_id: str) -> List[Dict[str, Any]]:
        """List all assignments created by a specific teacher."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM teacher_assignments WHERE teacher_id = ? ORDER BY created_at DESC",
                (teacher_id,),
            )
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"Error listing teacher assignments: {e}")
            return []

    def list_student_teacher_assignments(self, teacher_id: str) -> List[Dict[str, Any]]:
        """Return all assignments whose teacher_id matches the student's assigned teacher."""
        return self.list_teacher_assignments(teacher_id)

    def list_all_teacher_assignments(self) -> List[Dict[str, Any]]:
        """Admin view – return every teacher assignment."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT ta.*, u.name AS teacher_name "
                "FROM teacher_assignments ta "
                "LEFT JOIN users u ON u.teacher_id = ta.teacher_id AND u.role = 'teacher' "
                "ORDER BY ta.created_at DESC"
            )
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"Error listing all teacher assignments: {e}")
            return []

    def get_teacher_assignment(self, assignment_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single teacher assignment by id."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM teacher_assignments WHERE id = ?", (assignment_id,))
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error fetching assignment: {e}")
            return None

    def delete_teacher_assignment(self, assignment_id: str, teacher_id: str) -> Dict[str, Any]:
        """Delete an assignment – only if it belongs to the requesting teacher."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "DELETE FROM teacher_assignments WHERE id = ? AND teacher_id = ?",
                (assignment_id, teacher_id),
            )
            deleted = cursor.rowcount
            conn.commit()
            conn.close()
            if deleted:
                return {"success": True, "message": "Assignment deleted"}
            return {"success": False, "error": "Assignment not found or not yours"}
        except Exception as e:
            return {"success": False, "error": str(e)}


    # ==================== SUBMISSIONS ====================

    def create_submission(
        self,
        assignment_id: str,
        student_id: str,
        teacher_id: str,
        assignment_type: str,
        answer_text: str = "",
        quiz_answers: Optional[str] = None,
        max_marks: int = 0,
    ) -> Dict[str, Any]:
        """Create a new submission. Enforces one-attempt-per-student constraint."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            sid = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO submissions "
                "(id, assignment_id, student_id, teacher_id, assignment_type, "
                " answer_text, quiz_answers, max_marks, status) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'submitted')",
                (sid, assignment_id, student_id, teacher_id, assignment_type,
                 answer_text, quiz_answers, max_marks),
            )
            conn.commit()
            conn.close()
            return {"success": True, "submission_id": sid}
        except sqlite3.IntegrityError:
            return {"success": False, "error": "You have already submitted this assignment."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def update_submission_evaluation(
        self,
        submission_id: str,
        marks_obtained: float,
        evaluation_feedback: str,
    ) -> Dict[str, Any]:
        """Store AI evaluation results on a submission."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            cursor.execute(
                "UPDATE submissions SET marks_obtained=?, evaluation_feedback=?, status='evaluated' "
                "WHERE id=?",
                (marks_obtained, evaluation_feedback, submission_id),
            )
            conn.commit()
            conn.close()
            return {"success": True}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_submission_by_student_assignment(
        self, student_id: str, assignment_id: str
    ) -> Optional[Dict[str, Any]]:
        """Check if a student has already submitted a given assignment."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM submissions WHERE student_id=? AND assignment_id=?",
                (student_id, assignment_id),
            )
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error checking submission: {e}")
            return None

    def list_student_submissions(self, student_id: str) -> List[Dict[str, Any]]:
        """All submissions for a student, joined with assignment title."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                """
                SELECT s.*,
                       ta.title        AS assignment_title,
                       ta.type         AS assignment_type_label,
                       ta.marks        AS total_marks,
                       ta.due_date     AS due_date
                FROM   submissions s
                JOIN   teacher_assignments ta ON ta.id = s.assignment_id
                WHERE  s.student_id = ?
                ORDER  BY s.submitted_at DESC
                """,
                (student_id,),
            )
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"Error listing student submissions: {e}")
            return []

    # ==================== AI CHAT ====================

    def create_chat(self, student_id: str, title: str = "New Chat") -> Dict[str, Any]:
        try:
            conn   = self._get_connection()
            cursor = conn.cursor()
            cid    = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO ai_chats (id, student_id, title) VALUES (?, ?, ?)",
                (cid, student_id, title),
            )
            conn.commit()
            conn.close()
            return {"success": True, "chat_id": cid}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def update_chat_title(self, chat_id: str, title: str) -> None:
        try:
            conn = self._get_connection()
            conn.execute("UPDATE ai_chats SET title=? WHERE id=?", (title[:80], chat_id))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[chat] update_chat_title: {e}")

    def get_chat(self, chat_id: str) -> Optional[Dict[str, Any]]:
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            row  = conn.execute("SELECT * FROM ai_chats WHERE id=?", (chat_id,)).fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            print(f"[chat] get_chat: {e}")
            return None

    def list_student_chats(self, student_id: str) -> List[Dict[str, Any]]:
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM ai_chats WHERE student_id=? ORDER BY created_at DESC",
                (student_id,),
            ).fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[chat] list_student_chats: {e}")
            return []

    def delete_chat(self, chat_id: str, student_id: str) -> Dict[str, Any]:
        try:
            conn = self._get_connection()
            conn.execute(
                "DELETE FROM ai_messages WHERE chat_id=?", (chat_id,)
            )
            deleted = conn.execute(
                "DELETE FROM ai_chats WHERE id=? AND student_id=?",
                (chat_id, student_id),
            ).rowcount
            conn.commit()
            conn.close()
            if deleted:
                return {"success": True}
            return {"success": False, "error": "Chat not found or access denied."}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def add_message(self, chat_id: str, sender: str, content: str) -> Dict[str, Any]:
        try:
            conn = self._get_connection()
            mid  = str(uuid.uuid4())
            conn.execute(
                "INSERT INTO ai_messages (id, chat_id, sender, content) VALUES (?, ?, ?, ?)",
                (mid, chat_id, sender, content),
            )
            conn.commit()
            conn.close()
            return {"success": True, "message_id": mid}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_chat_messages(self, chat_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            rows = conn.execute(
                "SELECT * FROM ai_messages WHERE chat_id=? ORDER BY created_at ASC LIMIT ?",
                (chat_id, limit),
            ).fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"[chat] get_chat_messages: {e}")
            return []

    # ==================== UPLOADED NOTES ====================

    def save_uploaded_note(
        self,
        teacher_id: str,
        title: str,
        description: str,
        file_name: str,
        file_path: str,
        file_type: str,
        file_size: int,
        extracted_text: str = "",
    ) -> Dict[str, Any]:
        """Persist a teacher-uploaded file record."""
        try:
            conn   = self._get_connection()
            cursor = conn.cursor()
            nid    = str(uuid.uuid4())
            cursor.execute(
                "INSERT INTO uploaded_notes "
                "(id, teacher_id, title, description, file_name, file_path, "
                " file_type, file_size, extracted_text) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (nid, teacher_id, title, description, file_name, file_path,
                 file_type, file_size, extracted_text),
            )
            conn.commit()
            conn.close()
            return {"success": True, "note_id": nid}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def get_uploaded_note(self, note_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a single uploaded note by id."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute("SELECT * FROM uploaded_notes WHERE id = ?", (note_id,))
            row = cursor.fetchone()
            conn.close()
            return dict(row) if row else None
        except Exception as e:
            print(f"Error fetching uploaded note: {e}")
            return None

    def list_uploaded_notes_by_teacher(self, teacher_id: str) -> List[Dict[str, Any]]:
        """All notes uploaded by a specific teacher."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                "SELECT * FROM uploaded_notes WHERE teacher_id = ? ORDER BY created_at DESC",
                (teacher_id,),
            )
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"Error listing uploaded notes: {e}")
            return []

    def list_uploaded_notes_for_student(self, teacher_id: str) -> List[Dict[str, Any]]:
        """Notes visible to a student (their assigned teacher's notes)."""
        return self.list_uploaded_notes_by_teacher(teacher_id)

    def delete_uploaded_note(self, note_id: str, teacher_id: str) -> Dict[str, Any]:
        """Delete a note – only if it belongs to the requesting teacher."""
        try:
            conn = self._get_connection()
            cursor = conn.cursor()
            # fetch path before deleting so caller can remove the file
            cursor.execute(
                "SELECT file_path FROM uploaded_notes WHERE id = ? AND teacher_id = ?",
                (note_id, teacher_id),
            )
            row = cursor.fetchone()
            if not row:
                conn.close()
                return {"success": False, "error": "Note not found or access denied."}
            file_path = row[0]
            cursor.execute(
                "DELETE FROM uploaded_notes WHERE id = ? AND teacher_id = ?",
                (note_id, teacher_id),
            )
            conn.commit()
            conn.close()
            return {"success": True, "file_path": file_path}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def list_submissions_by_assignment(self, assignment_id: str) -> List[Dict[str, Any]]:
        """All submissions for an assignment, joined with student details."""
        try:
            conn = self._get_connection()
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            cursor.execute(
                f"""
                SELECT s.*,
                       u.name         AS student_name,
                       u.srn_number   AS srn_number,
                       u.branch       AS branch,
                       u.email        AS student_email
                FROM   submissions s
                JOIN   users u ON u.id = s.student_id
                WHERE  s.assignment_id = ?
                ORDER  BY s.submitted_at DESC
                """,
                (assignment_id,),
            )
            rows = cursor.fetchall()
            conn.close()
            return [dict(r) for r in rows]
        except Exception as e:
            print(f"Error listing submissions for assignment: {e}")
            return []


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
