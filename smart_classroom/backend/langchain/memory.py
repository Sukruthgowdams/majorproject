"""
LangChain conversation memory with SQLite persistence.
Enables contextual conversations that remember previous interactions.
"""

import sqlite3
import json
from typing import List, Dict, Any, Optional
from pathlib import Path
from datetime import datetime

from langchain.memory import ConversationBufferMemory
from langchain.schema import BaseMessage, HumanMessage, AIMessage
from backend.config.settings import settings


class SQLiteConversationMemory:
    """Conversation memory backed by SQLite for persistence."""
    
    def __init__(self):
        """Initialize memory storage."""
        # Use same database as main system
        db_path = settings.base_dir / "data" / "smart_classroom.db"
        self.db_path = str(db_path)
        self._init_table()
    
    def _init_table(self):
        """Create conversation history table if it doesn't exist."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS conversation_history (
                id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                timestamp TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_conversation_session ON conversation_history(session_id)"
        )
        
        conn.commit()
        conn.close()
    
    def add_message(self, session_id: str, role: str, content: str):
        """Add a message to conversation history."""
        import uuid
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("""
            INSERT INTO conversation_history (id, session_id, role, content, timestamp)
            VALUES (?, ?, ?, ?, ?)
        """, (
            str(uuid.uuid4()),
            session_id,
            role,
            content,
            datetime.utcnow().isoformat()
        ))
        
        conn.commit()
        conn.close()
    
    def get_messages(self, session_id: str, limit: int = 10) -> List[Dict[str, str]]:
        """Retrieve conversation history for a session."""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT role, content, timestamp
            FROM conversation_history
            WHERE session_id = ?
            ORDER BY timestamp DESC
            LIMIT ?
        """, (session_id, limit))
        
        rows = cursor.fetchall()
        conn.close()
        
        # Return in chronological order (oldest first)
        return [dict(row) for row in reversed(rows)]
    
    def clear_session(self, session_id: str):
        """Clear conversation history for a session."""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute("DELETE FROM conversation_history WHERE session_id = ?", (session_id,))
        
        conn.commit()
        conn.close()
    
    def get_langchain_memory(self, session_id: str) -> ConversationBufferMemory:
        """
        Get a LangChain ConversationBufferMemory instance for a session.
        Loads existing history from database.
        """
        memory = ConversationBufferMemory(
            return_messages=True,
            memory_key="chat_history"
        )
        
        # Load existing messages
        messages = self.get_messages(session_id)
        
        for msg in messages:
            if msg['role'] == 'human':
                memory.chat_memory.add_user_message(msg['content'])
            elif msg['role'] == 'ai':
                memory.chat_memory.add_ai_message(msg['content'])
        
        return memory
    
    def save_conversation(self, session_id: str, question: str, answer: str):
        """Save a Q&A pair to conversation history."""
        self.add_message(session_id, "human", question)
        self.add_message(session_id, "ai", answer)
    
    def get_conversation_summary(self, session_id: str) -> str:
        """Get a text summary of the conversation."""
        messages = self.get_messages(session_id)
        
        if not messages:
            return "No conversation history."
        
        summary_parts = []
        for msg in messages:
            role = "User" if msg['role'] == 'human' else "AI"
            summary_parts.append(f"{role}: {msg['content'][:100]}...")
        
        return "\n".join(summary_parts)


# Global instance
_memory_instance: Optional[SQLiteConversationMemory] = None


def get_conversation_memory() -> SQLiteConversationMemory:
    """Get or create the global conversation memory instance."""
    global _memory_instance
    
    if _memory_instance is None:
        _memory_instance = SQLiteConversationMemory()
    
    return _memory_instance
