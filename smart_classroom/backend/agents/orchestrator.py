"""
Orchestrator - Routes requests to appropriate agents using LLM-based decision making.
"""

import json
from typing import Dict, Any

from groq import Groq

from backend.config.settings import settings
from backend.agents.prompt_templates import ORCHESTRATOR_PROMPT
from backend.agents.note_agent import get_note_agent
from backend.agents.doubt_agent import get_doubt_agent
from backend.agents.quiz_agent import get_quiz_agent
from backend.agents.summary_agent import get_summary_agent
from backend.agents.engagement_agent import get_engagement_agent


class Orchestrator:
    """Central orchestrator that routes requests to appropriate agents."""
    
    def __init__(self):
        """Initialize the orchestrator."""
        self.llm = self._initialize_llm()
        
        # Initialize all agents
        self.agents = {
            "note_agent": get_note_agent(),
            "doubt_agent": get_doubt_agent(),
            "quiz_agent": get_quiz_agent(),
            "summary_agent": get_summary_agent(),
            "engagement_agent": get_engagement_agent()
        }
    
    def _initialize_llm(self):
        """Initialize the LLM for decision making."""
        if settings.groq_api_key:
            return Groq(api_key=settings.groq_api_key)
        else:
            raise ValueError("No Groq API key configured")
    
    def route(self, user_request: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Route a user request to the appropriate agent.
        
        Args:
            user_request: The user's request/query
            context: Optional context information
            
        Returns:
            Agent's response
        """
        try:
            # Get routing decision from LLM
            decision = self._get_routing_decision(user_request)
            
            if not decision.get("success", False):
                return {
                    "success": False,
                    "error": "Failed to determine appropriate action",
                    "data": {}
                }
            
            action = decision.get("action")
            params = decision.get("params", {})
            
            # Add context to params if provided
            if context:
                params.update(context)
            
            # Route to appropriate agent
            if action in self.agents:
                agent = self.agents[action]
                response = agent.handle(params)
                
                # Add routing information to response
                response["routed_to"] = action
                response["routing_confidence"] = decision.get("confidence", 0.0)
                
                return response
            else:
                return {
                    "success": False,
                    "error": f"Unknown action: {action}",
                    "data": {}
                }
        
        except Exception as e:
            return {
                "success": False,
                "error": f"Orchestration error: {str(e)}",
                "data": {}
            }
    
    def _get_routing_decision(self, user_request: str) -> Dict[str, Any]:
        """
        Use LLM to determine which agent should handle the request.
        
        Args:
            user_request: The user's request
            
        Returns:
            Dictionary with action, params, and confidence
        """
        try:
            # Create prompt
            prompt = ORCHESTRATOR_PROMPT.format(user_request=user_request)
            
            # Call Groq API
            completion = self.llm.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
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
                # Extract JSON from response (handle markdown code blocks)
                content = response_text.strip()
                
                # Remove markdown code blocks if present
                if content.startswith("```"):
                    lines = content.split("\n")
                    content = "\n".join(lines[1:-1]) if len(lines) > 2 else content
                    if content.startswith("json"):
                        content = content[4:].strip()
                
                decision = json.loads(content)
                
                # Validate decision structure
                if "action" not in decision or "params" not in decision:
                    raise ValueError("Invalid decision structure")
                
                decision["success"] = True
                return decision
            
            except (json.JSONDecodeError, ValueError) as e:
                # Fallback: try to determine action from keywords
                return self._fallback_routing(user_request)
        
        except Exception as e:
            print(f"Error in routing decision: {e}")
            return {"success": False, "error": str(e)}
    
    def _fallback_routing(self, user_request: str) -> Dict[str, Any]:
        """
        Fallback routing based on keyword matching.
        
        Args:
            user_request: The user's request
            
        Returns:
            Basic routing decision
        """
        request_lower = user_request.lower()
        
        # Keyword-based routing
        if any(word in request_lower for word in ["quiz", "test", "assessment", "questions"]):
            return {
                "success": True,
                "action": "quiz_agent",
                "params": {
                    "topic": user_request,
                    "num_questions": 5,
                    "difficulty": "medium",
                    "question_types": ["mcq", "fill_blank", "short_answer"]
                },
                "confidence": 0.6
            }
        
        elif any(word in request_lower for word in ["note", "summarize", "summary", "organize"]):
            return {
                "success": True,
                "action": "note_agent",
                "params": {
                    "content": user_request,
                    "style": "structured"
                },
                "confidence": 0.6
            }
        
        elif any(word in request_lower for word in ["?", "what", "how", "why", "explain", "tell me"]):
            return {
                "success": True,
                "action": "doubt_agent",
                "params": {
                    "question": user_request
                },
                "confidence": 0.7
            }
        
        elif any(word in request_lower for word in ["session", "recap", "overview"]):
            return {
                "success": True,
                "action": "summary_agent",
                "params": {
                    "session_id": "current",
                    "events": []
                },
                "confidence": 0.5
            }
        
        else:
            # Default to doubt agent for general queries
            return {
                "success": True,
                "action": "doubt_agent",
                "params": {
                    "question": user_request
                },
                "confidence": 0.5
            }


# Global orchestrator instance
_orchestrator = None


def get_orchestrator() -> Orchestrator:
    """Get or create the global orchestrator instance."""
    global _orchestrator
    if _orchestrator is None:
        _orchestrator = Orchestrator()
    return _orchestrator
