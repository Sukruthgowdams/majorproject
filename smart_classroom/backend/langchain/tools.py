"""
LangChain Tools wrapping existing Smart Classroom agents.
Enables better orchestration and error handling.
"""

from typing import Any, Dict
from langchain.tools import Tool
from langchain.agents import AgentExecutor, create_react_agent
from langchain.prompts import PromptTemplate
from langchain_groq import ChatGroq

from backend.agents.note_agent import get_note_agent
from backend.agents.quiz_agent import get_quiz_agent
from backend.agents.doubt_agent import get_doubt_agent
from backend.agents.summary_agent import get_summary_agent
from backend.agents.engagement_agent import get_engagement_agent
from backend.config.settings import settings


def create_note_tool() -> Tool:
    """Create a tool for note generation."""
    note_agent = get_note_agent()
    
    def run_note_generation(input_str: str) -> str:
        """Generate structured notes from content."""
        try:
            # Parse input (expecting JSON-like string or plain text)
            import json
            try:
                input_data = json.loads(input_str)
            except:
                # If not JSON, treat as content
                input_data = {"content": input_str, "style": "structured"}
            
            result = note_agent.handle(input_data)
            
            if result.get("success"):
                return f"Notes generated successfully! Title: {result['data'].get('title', 'N/A')}"
            else:
                return f"Error generating notes: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Tool error: {str(e)}"
    
    return Tool(
        name="GenerateNotes",
        func=run_note_generation,
        description="Useful for generating structured educational notes from course content. Input should be the content text or JSON with 'content' and 'style' fields."
    )


def create_quiz_tool() -> Tool:
    """Create a tool for quiz generation."""
    quiz_agent = get_quiz_agent()
    
    def run_quiz_generation(input_str: str) -> str:
        """Generate a quiz on a topic."""
        try:
            import json
            try:
                input_data = json.loads(input_str)
            except:
                # Default quiz parameters
                input_data = {
                    "topic": input_str,
                    "num_questions": 5,
                    "difficulty": "medium"
                }
            
            result = quiz_agent.handle(input_data)
            
            if result.get("success"):
                quiz_data = result.get('data', {})
                return f"Quiz created with {len(quiz_data.get('questions', []))} questions on {quiz_data.get('topic', 'unknown topic')}"
            else:
                return f"Error generating quiz: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Tool error: {str(e)}"
    
    return Tool(
        name="GenerateQuiz",
        func=run_quiz_generation,
        description="Useful for creating quizzes and assessments. Input should be the topic or JSON with 'topic', 'num_questions', and 'difficulty' fields."
    )


def create_qa_tool() -> Tool:
    """Create a tool for question answering."""
    doubt_agent = get_doubt_agent()
    
    def run_qa(input_str: str) -> str:
        """Answer a student question using RAG."""
        try:
            result = doubt_agent.handle({"question": input_str})
            
            if result.get("success"):
                return result['data']['answer']
            else:
                return f"Error answering question: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Tool error: {str(e)}"
    
    return Tool(
        name="AnswerQuestion",
        func=run_qa,
        description="Useful for answering student questions using the course materials knowledge base. Input should be the question text."
    )


def create_summary_tool() -> Tool:
    """Create a tool for session summarization."""
    summary_agent = get_summary_agent()
    
    def run_summarization(input_str: str) -> str:
        """Create a session summary."""
        try:
            import json
            try:
                input_data = json.loads(input_str)
            except:
                input_data = {"session_id": input_str}
            
            result = summary_agent.handle(input_data)
            
            if result.get("success"):
                return f"Summary created for session {input_data.get('session_id', 'unknown')}"
            else:
                return f"Error creating summary: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Tool error: {str(e)}"
    
    return Tool(
        name="CreateSummary",
        func=run_summarization,
        description="Useful for creating session summaries. Input should be a session ID or JSON with session data."
    )


def create_engagement_tool() -> Tool:
    """Create a tool for engagement tracking."""
    engagement_agent = get_engagement_agent()
    
    def run_engagement(input_str: str) -> str:
        """Track or analyze engagement."""
        try:
            import json
            try:
                input_data = json.loads(input_str)
            except:
                input_data = {"action_type": "analyze", "student_id": input_str}
            
            result = engagement_agent.handle(input_data)
            
            if result.get("success"):
                return f"Engagement processed successfully"
            else:
                return f"Error processing engagement: {result.get('error', 'Unknown error')}"
        except Exception as e:
            return f"Tool error: {str(e)}"
    
    return Tool(
        name="TrackEngagement",
        func=run_engagement,
        description="Useful for tracking or analyzing student engagement. Input should be student ID or JSON with engagement data."
    )


def get_all_tools() -> list:
    """Get all available tools."""
    return [
        create_qa_tool(),
        create_note_tool(),
        create_quiz_tool(),
        create_summary_tool(),
        create_engagement_tool()
    ]


def create_smart_classroom_agent() -> AgentExecutor:
    """
    Create a LangChain agent that can use all Smart Classroom tools.
    
    Returns:
        AgentExecutor configured with all tools
    """
    # Initialize LLM
    llm = ChatGroq(
        groq_api_key=settings.groq_api_key,
        model_name=settings.llm_model,
        temperature=0.7
    )
    
    # Get all tools
    tools = get_all_tools()
    
    # Create prompt template for ReAct agent
    template = """You are an intelligent AI assistant for a Smart Classroom Management System.
You have access to the following tools to help students and teachers:

{tools}

Use the following format:

Question: the input question or task you must solve
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original input question

Begin!

Question: {input}
Thought: {agent_scratchpad}"""
    
    prompt = PromptTemplate.from_template(template)
    
    # Create agent
    agent = create_react_agent(
        llm=llm,
        tools=tools,
        prompt=prompt
    )
    
    # Create executor
    agent_executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=5
    )
    
    return agent_executor


# Global instance
_agent_executor = None


def get_agent_executor() -> AgentExecutor:
    """Get or create the global agent executor."""
    global _agent_executor
    
    if _agent_executor is None:
        _agent_executor = create_smart_classroom_agent()
        print("SUCCESS: LangChain Agent Executor initialized")
    
    return _agent_executor
