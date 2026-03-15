"""
Doubt Agent - Answers student questions using RAG.
"""

from typing import Dict, Any

from backend.rag.rag_qa import get_rag_qa
from backend.utils.sqlite_client import get_supabase_client
from backend.langchain.memory import get_conversation_memory
from backend.rag.scope_detection import answer_question_with_scope_detection


class DoubtAgent:
    """Agent for answering student questions using RAG."""
    
    def __init__(self):
        """Initialize the doubt agent."""
        self.rag_qa = get_rag_qa()
        self.supabase = get_supabase_client()
        self.memory = get_conversation_memory()
    
    def handle(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Answer a student's question using RAG.
        
        Args:
            input_data: Dictionary with 'question' and optional 'context'
            
        Returns:
            Dictionary with answer and sources
        """
        try:
            question = input_data.get("question", "")
            context = input_data.get("context")
            session_id = input_data.get("session_id")
            student_id = input_data.get("student_id")
            
            if not question:
                return {
                    "success": False,
                    "error": "No question provided"
                }
            
            # Build context from conversation history if session_id provided
            if session_id:
                history = self.memory.get_messages(session_id, limit=5)
                if history:
                    context_parts = []
                    for msg in history:
                        role = "User" if msg['role'] == 'human' else "AI"
                        context_parts.append(f"{role}: {msg['content']}")
                    
                    conversation_context = "\n".join(context_parts)
                    if context:
                        context = f"Previous conversation:\n{conversation_context}\n\nAdditional context: {context}"
                    else:
                        context = f"Previous conversation:\n{conversation_context}"
            
            # Get answer from RAG system with scope detection
            try:
                result = answer_question_with_scope_detection(
                    self.rag_qa.vector_store,
                    self.rag_qa.llm,
                    question,
                    context
                )
            except Exception as e:
                print(f"[WARN] Scope detection failed, falling back to standard RAG: {e}")
                result = self.rag_qa.answer_question(question, context)
            
            # Save to conversation memory if session_id provided
            if session_id and result.get("success"):
                self.memory.save_conversation(
                    session_id,
                    question,
                    result.get("answer", "")
                )
            
            # Log engagement event if student_id and session_id provided
            if student_id and session_id:
                self.supabase.save_engagement_event({
                    "student_id": student_id,
                    "event_type": "question_asked",
                    "session_id": session_id,
                    "metadata": {
                        "question": question,
                        "answered": result.get("success", False)
                    }
                })
            
            return {
                "success": result.get("success", False),
                "action": "answer_question",
                "data": {
                    "question": question,
                    "answer": result.get("answer", ""),
                    "sources": result.get("sources", []),
                    "confidence": result.get("confidence", 0.0)
                },
                "confidence": result.get("confidence", 0.0),
                "sources": [s.get("content", "")[:100] for s in result.get("sources", [])]
            }
        
        except Exception as e:
            return {
                "success": False,
                "action": "answer_question",
                "error": str(e),
                "data": {
                    "question": input_data.get("question", ""),
                    "answer": "I encountered an error while processing your question.",
                    "sources": [],
                    "confidence": 0.0
                }
            }


# Global instance
_doubt_agent = None


def get_doubt_agent() -> DoubtAgent:
    """Get or create the global doubt agent instance."""
    global _doubt_agent
    if _doubt_agent is None:
        _doubt_agent = DoubtAgent()
    return _doubt_agent
