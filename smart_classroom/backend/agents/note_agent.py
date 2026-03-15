"""
Note Agent - Generates structured notes from course materials.
"""

import json
from typing import Dict, Any
from datetime import datetime
import uuid

from groq import Groq

from backend.config.settings import settings
from backend.agents.prompt_templates import NOTE_GENERATION_PROMPT
from backend.utils.sqlite_client import get_supabase_client


class NoteAgent:
    """Agent for generating structured notes from course materials."""
    
    def __init__(self):
        """Initialize the note agent."""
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
        Generate structured notes from content.
        
        Args:
            input_data: Dictionary with 'content' and optional 'style'
            
        Returns:
            Dictionary with generated notes
        """
        try:
            content = input_data.get("content", "")
            style = input_data.get("style", "structured")
            material_id = input_data.get("material_id")
            course_id = input_data.get("course_id")
            
            if not content:
                return {
                    "success": False,
                    "error": "No content provided for note generation"
                }
            
            # Generate notes using LLM
            prompt = NOTE_GENERATION_PROMPT.format(content=content, style=style)
            
            # Call Groq API
            completion = self.llm.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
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
                # Try to extract JSON from markdown code blocks if present
                if "```json" in response_text:
                    start = response_text.find("```json") + 7
                    end = response_text.find("```", start)
                    response_text = response_text[start:end].strip()
                elif "```" in response_text:
                    start = response_text.find("```") + 3
                    end = response_text.find("```", start)
                    response_text = response_text[start:end].strip()
                
                notes_data = json.loads(response_text)
            except (json.JSONDecodeError, ValueError) as e:
                print(f"[WARN] Failed to parse notes JSON: {e}")
                print(f"[WARN] Response text: {response_text[:200]}...")
                # If not valid JSON, create structured response
                notes_data = {
                    "title": "Generated Notes",
                    "sections": [{
                        "heading": "Content",
                        "content": response_text,
                        "key_points": []
                    }],
                    "summary": response_text[:200],
                    "key_takeaways": []
                }
            
            # Add metadata
            note_id = str(uuid.uuid4())
            notes_data["note_id"] = note_id
            notes_data["material_id"] = material_id
            notes_data["course_id"] = course_id
            notes_data["created_at"] = datetime.utcnow().isoformat()
            
            # Save to database
            saved_note = self.supabase.save_note(notes_data)
            
            return {
                "success": True,
                "action": "generate_notes",
                "data": notes_data,
                "confidence": 0.85
            }
        
        except Exception as e:
            return {
                "success": False,
                "action": "generate_notes",
                "error": str(e),
                "data": {}
            }


# Global instance
_note_agent = None


def get_note_agent() -> NoteAgent:
    """Get or create the global note agent instance."""
    global _note_agent
    if _note_agent is None:
        _note_agent = NoteAgent()
    return _note_agent
