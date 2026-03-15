"""
Engagement Agent - Tracks and analyzes student engagement.
"""

import json
from typing import Dict, Any, List
from datetime import datetime

from groq import Groq

from backend.config.settings import settings
from backend.agents.prompt_templates import ENGAGEMENT_ANALYSIS_PROMPT
from backend.utils.sqlite_client import get_supabase_client


class EngagementAgent:
    """Agent for tracking and analyzing student engagement."""
    
    def __init__(self):
        """Initialize the engagement agent."""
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
        Track engagement event or analyze engagement.
        
        Args:
            input_data: Dictionary with engagement data
            
        Returns:
            Dictionary with engagement metrics or confirmation
        """
        try:
            action_type = input_data.get("action_type", "track")
            
            if action_type == "track":
                return self._track_event(input_data)
            elif action_type == "analyze":
                return self._analyze_engagement(input_data)
            else:
                return {
                    "success": False,
                    "error": f"Unknown action type: {action_type}"
                }
        
        except Exception as e:
            return {
                "success": False,
                "action": "track_engagement",
                "error": str(e),
                "data": {}
            }
    
    def _track_event(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Track a single engagement event."""
        student_id = input_data.get("student_id", "")
        event_type = input_data.get("event_type", "")
        session_id = input_data.get("session_id", "")
        metadata = input_data.get("metadata", {})
        
        if not all([student_id, event_type, session_id]):
            return {
                "success": False,
                "error": "Missing required fields: student_id, event_type, session_id"
            }
        
        # Save event
        event_data = {
            "student_id": student_id,
            "event_type": event_type,
            "session_id": session_id,
            "metadata": metadata,
            "timestamp": datetime.utcnow().isoformat()
        }
        
        result = self.supabase.save_engagement_event(event_data)
        
        return {
            "success": True,
            "action": "track_engagement",
            "data": {
                "event_logged": True,
                "event_type": event_type,
                "student_id": student_id
            },
            "confidence": 1.0
        }
    
    def _analyze_engagement(self, input_data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze engagement for a student."""
        student_id = input_data.get("student_id", "")
        
        if not student_id:
            return {
                "success": False,
                "error": "No student_id provided for analysis"
            }
        
        # Get student's engagement events
        events = self.supabase.get_student_engagement(student_id)
        
        if not events:
            return {
                "success": True,
                "action": "analyze_engagement",
                "data": {
                    "student_id": student_id,
                    "engagement_score": 0.0,
                    "total_events": 0,
                    "message": "No engagement data found for this student."
                },
                "confidence": 1.0
            }
        
        # Generate analysis using LLM
        events_summary = self._format_events(events)
        
        prompt = ENGAGEMENT_ANALYSIS_PROMPT.format(
            student_id=student_id,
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
            temperature=0.5,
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
            analysis_data = json.loads(response_text)
        except json.JSONDecodeError:
            # Fallback analysis
            analysis_data = self._generate_fallback_analysis(events)
        
        analysis_data["student_id"] = student_id
        
        return {
            "success": True,
            "action": "analyze_engagement",
            "data": analysis_data,
            "confidence": 0.80
        }
    
    def _format_events(self, events: List[Dict[str, Any]]) -> str:
        """Format events for LLM consumption."""
        event_summary = {}
        for event in events:
            event_type = event.get("event_type", "unknown")
            event_summary[event_type] = event_summary.get(event_type, 0) + 1
        
        summary_lines = [f"Total events: {len(events)}"]
        for event_type, count in event_summary.items():
            summary_lines.append(f"- {event_type}: {count}")
        
        return "\n".join(summary_lines)
    
    def _generate_fallback_analysis(self, events: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Generate basic analysis if LLM parsing fails."""
        event_types = {}
        for event in events:
            event_type = event.get("event_type", "unknown")
            event_types[event_type] = event_types.get(event_type, 0) + 1
        
        # Simple engagement score calculation
        score = min(len(events) * 2, 100)
        
        return {
            "engagement_score": score,
            "total_events": len(events),
            "breakdown": event_types,
            "strengths": ["Active participation"] if len(events) > 10 else [],
            "areas_for_improvement": ["Increase engagement"] if len(events) < 10 else [],
            "recommendations": ["Continue active learning"]
        }


# Global instance
_engagement_agent = None


def get_engagement_agent() -> EngagementAgent:
    """Get or create the global engagement agent instance."""
    global _engagement_agent
    if _engagement_agent is None:
        _engagement_agent = EngagementAgent()
    return _engagement_agent
