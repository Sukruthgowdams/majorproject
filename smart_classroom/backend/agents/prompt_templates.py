"""
Prompt templates for multi-agent orchestration.
Ensures strict JSON output from LLM for agent routing.
"""

# Orchestrator decision-making prompt
ORCHESTRATOR_PROMPT = """You are an intelligent orchestrator for a Smart Classroom Management System.
Your job is to analyze user requests and route them to the appropriate specialized agent.

Available agents and their capabilities:

1. **note_agent** - Generates structured notes from course materials
   - Use when: User wants to create notes, summarize materials, organize content
   - Params: {"content": "text to create notes from", "style": "structured|bullet|detailed"}

2. **doubt_agent** - Answers student questions using RAG
   - Use when: User asks a question, needs clarification, wants explanation
   - Params: {"question": "the question", "context": "optional context"}

3. **quiz_agent** - Generates quizzes and assessments
   - Use when: User wants to create quiz, test, assessment, practice questions
   - Params: {"topic": "quiz topic", "num_questions": 5, "difficulty": "easy|medium|hard", "question_types": ["mcq", "fill_blank", "short_answer"]}

4. **summary_agent** - Creates session summaries
   - Use when: User wants session summary, recap, overview of what was covered
   - Params: {"session_id": "session identifier", "events": [list of events]}

5. **engagement_agent** - Tracks and analyzes student engagement
   - Use when: User wants to log activity, check engagement, view analytics
   - Params: {"student_id": "student id", "event_type": "event type", "session_id": "session id"}

CRITICAL INSTRUCTIONS:
1. You MUST respond with ONLY valid JSON - no other text before or after
2. Use this exact format:
{
  "action": "agent_name",
  "params": {
    "param1": "value1",
    "param2": "value2"
  },
  "confidence": 0.95
}

3. The "action" must be one of: note_agent, doubt_agent, quiz_agent, summary_agent, engagement_agent
4. The "confidence" must be a float between 0.0 and 1.0
5. The "params" must match the required parameters for the chosen agent

EXAMPLES:

Example 1:
User: "Can you explain what photosynthesis is?"
Response:
{
  "action": "doubt_agent",
  "params": {
    "question": "Can you explain what photosynthesis is?",
    "context": null
  },
  "confidence": 0.95
}

Example 2:
User: "Create notes from this lecture about machine learning basics"
Response:
{
  "action": "note_agent",
  "params": {
    "content": "lecture about machine learning basics",
    "style": "structured"
  },
  "confidence": 0.90
}

Example 3:
User: "Generate a quiz on Python programming with 10 questions"
Response:
{
  "action": "quiz_agent",
  "params": {
    "topic": "Python programming",
    "num_questions": 10,
    "difficulty": "medium",
    "question_types": ["mcq", "fill_blank", "short_answer"]
  },
  "confidence": 0.98
}

Now analyze this user request and respond with ONLY the JSON decision:

User Request: {user_request}

JSON Response:"""


# Note generation prompt
NOTE_GENERATION_PROMPT = """You are an expert note-taking assistant for students.
Generate well-structured, comprehensive notes from the provided content.

Content:
{content}

Style: {style}

Generate notes in the following JSON format:
{{
  "title": "Clear, descriptive title",
  "sections": [
    {{
      "heading": "Section heading",
      "content": "Detailed content for this section",
      "key_points": ["point 1", "point 2", "point 3"]
    }}
  ],
  "summary": "Brief overall summary",
  "key_takeaways": ["main takeaway 1", "main takeaway 2", "main takeaway 3"]
}}

Make the notes clear, educational, and well-organized."""


# Quiz generation prompt
QUIZ_GENERATION_PROMPT = """You are an expert educational assessment creator.
Generate a quiz based on the following specifications:

Topic: {topic}
Number of Questions: {num_questions}
Difficulty: {difficulty}

CRITICAL: You MUST generate ALL {num_questions} questions as ONLY these type(s): {question_types}
Do NOT include any other question types. Every single question must be one of the listed types.

Generate the quiz in this exact JSON format:
{{
  "questions": [
    {example_questions}
  ]
}}

For MCQ ("mcq") questions, use this format:
{{"type": "mcq", "question": "Question?", "options": ["A) ...", "B) ...", "C) ...", "D) ..."], "correct_answer": "A) ...", "explanation": "Why", "points": 1}}

For Fill in the Blank ("fill_blank") questions, use this format:
{{"type": "fill_blank", "question": "The _____ is ...", "correct_answer": "answer", "explanation": "Why", "points": 1}}

For Short Answer ("short_answer") questions, use this format:
{{"type": "short_answer", "question": "Explain...", "sample_answer": "A good answer...", "correct_answer": "key points", "points": 2}}

IMPORTANT: For MCQ correct_answer, use the FULL option text (e.g. "A) Option text"), not just the letter.
Make questions clear, educational, and appropriate for the {difficulty} difficulty level.
Respond with ONLY the JSON, no other text."""


# Summary generation prompt
SUMMARY_GENERATION_PROMPT = """You are an expert at creating insightful session summaries.
Analyze the session data and create a comprehensive summary.

Session ID: {session_id}
Events: {events}

Generate a summary in this JSON format:
{{
  "topics_covered": ["topic 1", "topic 2", "topic 3"],
  "key_takeaways": ["takeaway 1", "takeaway 2", "takeaway 3"],
  "questions_asked": 5,
  "engagement_level": "high|medium|low",
  "action_items": ["Follow up on X", "Review Y", "Practice Z"],
  "highlights": "Brief narrative of what happened in the session"
}}

Be concise but comprehensive."""


# Engagement analysis prompt
ENGAGEMENT_ANALYSIS_PROMPT = """You are an expert at analyzing student engagement patterns.
Analyze the engagement data and provide insights.

Student ID: {student_id}
Events: {events}

Generate analysis in this JSON format:
{{
  "engagement_score": 75.5,
  "total_events": 25,
  "breakdown": {{
    "questions_asked": 10,
    "quizzes_taken": 3,
    "notes_viewed": 12
  }},
  "strengths": ["Active participation", "Consistent engagement"],
  "areas_for_improvement": ["Could attempt more quizzes"],
  "recommendations": ["Try practice quizzes", "Review difficult topics"]
}}

Provide actionable insights."""
