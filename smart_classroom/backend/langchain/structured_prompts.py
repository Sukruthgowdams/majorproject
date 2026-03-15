"""
Structured prompt templates using LangChain ChatPromptTemplate.
Better than f-strings for maintainability and versioning.
"""

from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.output_parsers import PydanticOutputParser

from backend.langchain.output_models import (
    QuizOutput,
    NotesOutput,
    SessionSummaryOutput,
    EngagementAnalysisOutput
)


def create_quiz_prompt() -> tuple:
    """
    Create structured prompt for quiz generation.
    
    Returns:
        Tuple of (ChatPromptTemplate, PydanticOutputParser)
    """
    parser = PydanticOutputParser(pydantic_object=QuizOutput)
    
    system_template = """You are an expert educational assessment creator.
Generate high-quality quiz questions based on the specifications provided.

{format_instructions}

Important:
- Questions should be clear, educational, and appropriate for the difficulty level
- MCQ questions must have 4 options labeled A), B), C), D)
- Provide detailed explanations for each answer
- Ensure questions test understanding, not just memorization"""

    human_template = """Create a quiz with the following specifications:

Topic: {topic}
Number of Questions: {num_questions}
Difficulty: {difficulty}
Question Types: {question_types}

Generate the quiz now in the specified JSON format."""

    messages = [
        SystemMessagePromptTemplate.from_template(system_template),
        HumanMessagePromptTemplate.from_template(human_template)
    ]
    
    prompt = ChatPromptTemplate.from_messages(messages)
    
    return prompt, parser


def create_notes_prompt() -> tuple:
    """
    Create structured prompt for note generation.
    
    Returns:
        Tuple of (ChatPromptTemplate, PydanticOutputParser)
    """
    parser = PydanticOutputParser(pydantic_object=NotesOutput)
    
    system_template = """You are an expert note-taking assistant for students.
Generate well-structured, comprehensive notes from the provided content.

{format_instructions}

Important:
- Make notes clear, educational, and well-organized
- Use proper heading hierarchy
- Extract key points in bullet format
- Provide a concise summary
- Focus on main concepts and important details"""

    human_template = """Generate notes from the following content:

Content:
{content}

Style: {style}

Create structured notes now in the specified JSON format."""

    messages = [
        SystemMessagePromptTemplate.from_template(system_template),
        HumanMessagePromptTemplate.from_template(human_template)
    ]
    
    prompt = ChatPromptTemplate.from_messages(messages)
    
    return prompt, parser


def create_summary_prompt() -> tuple:
    """
    Create structured prompt for session summary.
    
    Returns:
        Tuple of (ChatPromptTemplate, PydanticOutputParser)
    """
    parser = PydanticOutputParser(pydantic_object=SessionSummaryOutput)
    
    system_template = """You are an expert at creating insightful session summaries.
Analyze the session data and create a comprehensive summary.

{format_instructions}

Important:
- Be concise but comprehensive
- Focus on key learnings and outcomes
- Provide actionable recommendations
- Assess engagement level accurately"""

    human_template = """Create a summary for this session:

Session ID: {session_id}
Events:
{events}

Generate the session summary in the specified JSON format."""

    messages = [
        SystemMessagePromptTemplate.from_template(system_template),
        HumanMessagePromptTemplate.from_template(human_template)
    ]
    
    prompt = ChatPromptTemplate.from_messages(messages)
    
    return prompt, parser


def create_engagement_prompt() -> tuple:
    """
    Create structured prompt for engagement analysis.
    
    Returns:
        Tuple of (ChatPromptTemplate, PydanticOutputParser)
    """
    parser = PydanticOutputParser(pydantic_object=EngagementAnalysisOutput)
    
    system_template = """You are an expert at analyzing student engagement patterns.
Analyze the engagement data and provide actionable insights.

{format_instructions}

Important:
- Calculate engagement score based on frequency and variety of activities
- Identify specific strengths and areas for improvement
- Provide concrete, actionable recommendations
- Be encouraging but honest in assessment"""

    human_template = """Analyze engagement for this student:

Student ID: {student_id}
Events:
{events}

Generate the engagement analysis in the specified JSON format."""

    messages = [
        SystemMessagePromptTemplate.from_template(system_template),
        HumanMessagePromptTemplate.from_template(human_template)
    ]
    
    prompt = ChatPromptTemplate.from_messages(messages)
    
    return prompt, parser
