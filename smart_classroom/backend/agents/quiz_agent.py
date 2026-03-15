"""
Quiz Agent - Generates quizzes and assessments.
"""

import json
from typing import Dict, Any, List
from datetime import datetime
import uuid

from groq import Groq

from backend.config.settings import settings
from backend.agents.prompt_templates import QUIZ_GENERATION_PROMPT
from backend.utils.sqlite_client import get_supabase_client


class QuizAgent:
    """Agent for generating quizzes and assessments."""
    
    def __init__(self):
        """Initialize the quiz agent."""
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
        Generate a quiz based on specifications.
        
        Args:
            input_data: Dictionary with quiz parameters
            
        Returns:
            Dictionary with generated quiz
        """
        try:
            topic = input_data.get("topic", "")
            num_questions = input_data.get("num_questions", 5)
            difficulty = input_data.get("difficulty", "medium")
            question_types = input_data.get("question_types", ["mcq", "fill_blank", "short_answer"])
            course_id = input_data.get("course_id")
            
            if not topic:
                return {
                    "success": False,
                    "error": "No topic provided for quiz generation"
                }
            
            # Prepare examples based on selected types
            examples = []
            if "mcq" in question_types:
                examples.append('{"type": "mcq", "question": "...", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], "correct_answer": "A) ...", "explanation": "...", "points": 1}')
            if "fill_blank" in question_types:
                examples.append('{"type": "fill_blank", "question": "...", "correct_answer": "...", "explanation": "...", "points": 1}')
            if "short_answer" in question_types:
                examples.append('{"type": "short_answer", "question": "...", "sample_answer": "...", "correct_answer": "...", "points": 2}')
            
            example_questions = ",\n    ".join(examples)

            # Generate quiz using LLM
            prompt = QUIZ_GENERATION_PROMPT.format(
                topic=topic,
                num_questions=num_questions,
                difficulty=difficulty,
                question_types=", ".join(question_types),
                example_questions=example_questions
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
                temperature=0.8,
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
                    # Extract content between ```json and ```
                    start = response_text.find("```json") + 7
                    end = response_text.find("```", start)
                    response_text = response_text[start:end].strip()
                elif "```" in response_text:
                    # Extract content between ``` and ```
                    start = response_text.find("```") + 3
                    end = response_text.find("```", start)
                    response_text = response_text[start:end].strip()
                
                quiz_data = json.loads(response_text)
                questions = quiz_data.get("questions", [])
                
                # Filter questions to only include requested types
                questions = [q for q in questions if q.get("type") in question_types]
                
                # If LLM generated too many, trim to num_questions
                if len(questions) > num_questions:
                    questions = questions[:num_questions]
            except (json.JSONDecodeError, ValueError) as e:
                print(f"[WARN] Failed to parse quiz JSON: {e}")
                print(f"[WARN] Response text: {response_text[:200]}...")
                # Fallback: create sample questions
                questions = self._generate_fallback_questions(topic, num_questions)
            
            # Calculate total points
            total_points = sum(q.get("points", 1) for q in questions)
            
            # Estimate time (2 minutes per question on average)
            estimated_time = len(questions) * 2
            
            # Create quiz object
            quiz_id = str(uuid.uuid4())
            quiz = {
                "quiz_id": quiz_id,
                "topic": topic,
                "questions": questions,
                "total_points": total_points,
                "estimated_time": estimated_time,
                "difficulty": difficulty,
                "course_id": course_id,
                "created_at": datetime.utcnow().isoformat()
            }
            
            # Save to database
            self.supabase.save_assignment(quiz)
            
            return {
                "success": True,
                "action": "generate_quiz",
                "data": quiz,
                "confidence": 0.88
            }
        
        except Exception as e:
            print(f"ERROR in quiz_agent.handle(): {type(e).__name__}: {str(e)}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "action": "generate_quiz",
                "error": str(e),
                "data": {}
            }
    
    def _generate_fallback_questions(self, topic: str, num_questions: int) -> List[Dict[str, Any]]:
        """Generate fallback questions if LLM response parsing fails."""
        questions = []
        
        for i in range(min(num_questions, 3)):
            if i == 0:
                questions.append({
                    "type": "mcq",
                    "question": f"What is a key concept in {topic}?",
                    "options": ["A) Option 1", "B) Option 2", "C) Option 3", "D) Option 4"],
                    "correct_answer": "A",
                    "explanation": "This is a sample question.",
                    "points": 1
                })
            elif i == 1:
                questions.append({
                    "type": "fill_blank",
                    "question": f"_____ is an important aspect of {topic}.",
                    "correct_answer": "Knowledge",
                    "explanation": "This is a sample question.",
                    "points": 1
                })
            else:
                questions.append({
                    "type": "short_answer",
                    "question": f"Explain the main idea of {topic} in 2-3 sentences.",
                    "sample_answer": "A comprehensive answer would cover the key concepts.",
                    "points": 2
                })
        
        return questions


# Global instance
_quiz_agent = None


def get_quiz_agent() -> QuizAgent:
    """Get or create the global quiz agent instance."""
    global _quiz_agent
    if _quiz_agent is None:
        _quiz_agent = QuizAgent()
    return _quiz_agent
