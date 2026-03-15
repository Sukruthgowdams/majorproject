"""
Agent demonstration script.
Shows how the multi-agent system works with various queries.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.agents.orchestrator import get_orchestrator
from backend.agents.note_agent import get_note_agent
from backend.agents.doubt_agent import get_doubt_agent
from backend.agents.quiz_agent import get_quiz_agent
from backend.agents.summary_agent import get_summary_agent
from backend.agents.engagement_agent import get_engagement_agent
import json


def print_section(title):
    """Print a formatted section header."""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60 + "\n")


def demo_orchestrator():
    """Demonstrate the orchestrator routing requests."""
    print_section("🎯 ORCHESTRATOR DEMO")
    
    orchestrator = get_orchestrator()
    
    test_queries = [
        "Can you explain what machine learning is?",
        "Generate notes from this lecture about Python programming",
        "Create a quiz on data structures with 5 questions",
        "Give me a summary of today's session",
    ]
    
    for query in test_queries:
        print(f"📝 Query: {query}")
        print("-" * 60)
        
        result = orchestrator.route(query)
        
        print(f"✅ Routed to: {result.get('routed_to', 'unknown')}")
        print(f"🎯 Confidence: {result.get('routing_confidence', 0.0):.2f}")
        print(f"📊 Success: {result.get('success', False)}")
        
        if result.get('error'):
            print(f"❌ Error: {result['error']}")
        
        print()


def demo_note_agent():
    """Demonstrate note generation."""
    print_section("📝 NOTE AGENT DEMO")
    
    note_agent = get_note_agent()
    
    sample_content = """
    Machine Learning is a subset of AI that enables systems to learn from data.
    There are three main types: supervised learning, unsupervised learning, and reinforcement learning.
    Common algorithms include linear regression, decision trees, and neural networks.
    """
    
    print("📚 Generating notes from sample content...")
    print("-" * 60)
    
    result = note_agent.handle({
        "content": sample_content,
        "style": "structured"
    })
    
    if result.get("success"):
        data = result.get("data", {})
        print(f"✅ Title: {data.get('title', 'N/A')}")
        print(f"📊 Sections: {len(data.get('sections', []))}")
        print(f"🎯 Confidence: {result.get('confidence', 0.0):.2f}")
    else:
        print(f"❌ Error: {result.get('error', 'Unknown error')}")


def demo_doubt_agent():
    """Demonstrate question answering."""
    print_section("❓ DOUBT AGENT DEMO")
    
    doubt_agent = get_doubt_agent()
    
    questions = [
        "What is supervised learning?",
        "Explain neural networks in simple terms"
    ]
    
    for question in questions:
        print(f"❓ Question: {question}")
        print("-" * 60)
        
        result = doubt_agent.handle({
            "question": question,
            "session_id": "demo_session",
            "student_id": "demo_student"
        })
        
        if result.get("success"):
            data = result.get("data", {})
            answer = data.get("answer", "No answer generated")
            print(f"💡 Answer: {answer[:200]}...")
            print(f"📚 Sources: {len(data.get('sources', []))}")
            print(f"🎯 Confidence: {data.get('confidence', 0.0):.2f}")
        else:
            print(f"❌ Error: {result.get('error', 'Unknown error')}")
        
        print()


def demo_quiz_agent():
    """Demonstrate quiz generation."""
    print_section("📊 QUIZ AGENT DEMO")
    
    quiz_agent = get_quiz_agent()
    
    print("🎯 Generating quiz on Python Programming...")
    print("-" * 60)
    
    result = quiz_agent.handle({
        "topic": "Python Programming Basics",
        "num_questions": 3,
        "difficulty": "medium",
        "question_types": ["mcq", "fill_blank"]
    })
    
    if result.get("success"):
        data = result.get("data", {})
        print(f"✅ Topic: {data.get('topic', 'N/A')}")
        print(f"📊 Questions: {len(data.get('questions', []))}")
        print(f"⏱️  Estimated Time: {data.get('estimated_time', 0)} minutes")
        print(f"🎯 Total Points: {data.get('total_points', 0)}")
        
        # Show first question
        questions = data.get('questions', [])
        if questions:
            print("\n📝 Sample Question:")
            q = questions[0]
            print(f"   Type: {q.get('type', 'unknown')}")
            print(f"   Q: {q.get('question', 'N/A')}")
    else:
        print(f"❌ Error: {result.get('error', 'Unknown error')}")


def demo_engagement_agent():
    """Demonstrate engagement tracking."""
    print_section("📈 ENGAGEMENT AGENT DEMO")
    
    engagement_agent = get_engagement_agent()
    
    # Track an event
    print("📝 Tracking engagement event...")
    print("-" * 60)
    
    track_result = engagement_agent.handle({
        "action_type": "track",
        "student_id": "demo_student",
        "event_type": "question_asked",
        "session_id": "demo_session",
        "metadata": {"question": "What is ML?"}
    })
    
    if track_result.get("success"):
        print("✅ Event tracked successfully")
    else:
        print(f"❌ Error: {track_result.get('error', 'Unknown error')}")
    
    print("\n📊 Analyzing engagement...")
    print("-" * 60)
    
    analyze_result = engagement_agent.handle({
        "action_type": "analyze",
        "student_id": "demo_student"
    })
    
    if analyze_result.get("success"):
        data = analyze_result.get("data", {})
        print(f"📈 Engagement Score: {data.get('engagement_score', 0):.1f}")
        print(f"📊 Total Events: {data.get('total_events', 0)}")
    else:
        print(f"❌ Error: {analyze_result.get('error', 'Unknown error')}")


def main():
    """Run all demos."""
    print("\n" + "=" * 60)
    print("  🤖 SMART CLASSROOM MULTI-AGENT SYSTEM DEMO")
    print("=" * 60)
    
    try:
        demo_orchestrator()
        demo_note_agent()
        demo_doubt_agent()
        demo_quiz_agent()
        demo_engagement_agent()
        
        print_section("✅ DEMO COMPLETE")
        print("All agents demonstrated successfully!")
        print("\nNote: Some features require:")
        print("  - Configured API keys in .env")
        print("  - Running Supabase instance")
        print("  - Ingested course materials for RAG")
        
    except Exception as e:
        print(f"\n❌ Error during demo: {e}")
        print("\nMake sure you have:")
        print("  1. Installed all dependencies: pip install -r requirements.txt")
        print("  2. Configured .env file with API keys")
        print("  3. Set up Supabase (optional for full functionality)")


if __name__ == "__main__":
    main()
