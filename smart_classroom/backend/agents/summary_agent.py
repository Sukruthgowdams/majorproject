"""
Summary Agent - Generates session summaries.
"""

import json
from typing import Dict, Any, List
from datetime import datetime

from groq import Groq

from backend.config.settings import settings
from backend.agents.prompt_templates import SUMMARY_GENERATION_PROMPT
from backend.utils.sqlite_client import get_supabase_client


class SummaryAgent:
    """Agent for generating session summaries."""
    
    def __init__(self):
        """Initialize the summary agent."""
        self.llm = self._initialize_llm()
        self.supabase = get_supabase_client()
    
    def _initialize_llm(self):
        """Initialize the LLM."""
        if settings.groq_api_key:
            return Groq(api_key=settings.groq_api_key)
        else:
            raise ValueError("No Groq API key configured")
    
    def handle(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate a session summary.
        
        Args:
            input_data: Dictionary with session_id and optional events list
            
        Returns:
            Dictionary with session summary
        """
        try:
            session_id = input_data.get("session_id", "")
            events = input_data.get("events", [])
            
            if not session_id:
                return {
                    "success": False,
                    "error": "No session_id provided"
                }
            
            # If events not provided, fetch from database
            if not events:
                events = self.supabase.get_session_engagement(session_id)
            
            # Generate summary using LLM
            events_summary = self._format_events(events)
            
            prompt = SUMMARY_GENERATION_PROMPT.format(
                session_id=session_id,
                events=events_summary
            )
            
            # Call Groq API
            completion = self.llm.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.6,
                max_tokens=settings.max_tokens,
                top_p=1,
                stream=True,
                stop=None
            )
            
            # Collect streaming response
            response_text = ""
            for chunk in completion:
                if chunk.choices[0].delta.content:
                    response_text += chunk.choices[0].delta.content
            
            # Parse JSON response
            try:
                summary_data = json.loads(response_text)
            except json.JSONDecodeError:
                # Fallback summary
                summary_data = self._generate_fallback_summary(events)
            
            # Add metadata
            summary_data["session_id"] = session_id
            summary_data["questions_asked"] = summary_data.get(
                "questions_asked",
                len([e for e in events if e.get("event_type") == "question_asked"])
            )
            
            # Save to database
            self.supabase.save_session_summary(summary_data)
            
            return {
                "success": True,
                "action": "generate_summary",
                "data": summary_data,
                "confidence": 0.82
            }
        
        except Exception as e:
            return {
                "success": False,
                "action": "generate_summary",
                "error": str(e),
                "data": {}
            }
    
    def _format_events(self, events: List[Dict[str, Any]]) -> str:
        """Format events for LLM consumption."""
        if not events:
            return "No events recorded for this session."
        
        formatted = []
        for event in events[:20]:  # Limit to 20 most recent events
            event_type = event.get("event_type", "unknown")
            timestamp = event.get("timestamp", "")
            metadata = event.get("metadata", {})
            
            formatted.append(f"- {event_type} at {timestamp}: {metadata}")
        
        return "\n".join(formatted)
    
    def _generate_fallback_summary(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate a basic summary if LLM parsing fails."""
        event_types = {}
        for event in events:
            event_type = event.get("event_type", "unknown")
            event_types[event_type] = event_types.get(event_type, 0) + 1
        
        return {
            "topics_covered": ["Various topics"],
            "key_takeaways": ["Session completed", f"{len(events)} total interactions"],
            "questions_asked": event_types.get("question_asked", 0),
            "engagement_level": "medium",
            "action_items": ["Review session materials"],
            "highlights": f"Session had {len(events)} engagement events."
        }


# Global instance
_summary_agent = None


def get_summary_agent() -> SummaryAgent:
    """Get or create the global summary agent instance."""
    global _summary_agent
    if _summary_agent is None:
        _summary_agent = SummaryAgent()
    return _summary_agent
