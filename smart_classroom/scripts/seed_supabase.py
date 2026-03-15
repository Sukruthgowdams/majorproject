"""
Seed Supabase database with initial data.
Run this after setting up your Supabase project.
"""

import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.utils.supabase_client import get_supabase_client
from datetime import datetime
import uuid


def seed_database():
    """Seed the database with sample data."""
    
    print("=" * 60)
    print("  🌱 SEEDING SUPABASE DATABASE")
    print("=" * 60)
    print()
    
    try:
        client = get_supabase_client()
        print("✅ Connected to Supabase")
        
        # Seed sample notes
        print("\n📝 Seeding sample notes...")
        
        sample_notes = [
            {
                "note_id": str(uuid.uuid4()),
                "title": "Introduction to Machine Learning",
                "content": {"text": "Comprehensive notes on ML fundamentals"},
                "sections": [
                    {
                        "heading": "What is Machine Learning?",
                        "content": "ML is a subset of AI that enables systems to learn from data.",
                        "key_points": ["Learns from data", "No explicit programming", "Improves with experience"]
                    }
                ],
                "summary": "Overview of machine learning concepts and applications",
                "key_points": ["Supervised learning", "Unsupervised learning", "Reinforcement learning"],
                "course_id": "CS101"
            },
            {
                "note_id": str(uuid.uuid4()),
                "title": "Python Programming Basics",
                "content": {"text": "Fundamental Python concepts"},
                "sections": [
                    {
                        "heading": "Variables and Data Types",
                        "content": "Python supports various data types including int, float, string, list, dict.",
                        "key_points": ["Dynamic typing", "Multiple data types", "Easy syntax"]
                    }
                ],
                "summary": "Core Python programming concepts",
                "key_points": ["Variables", "Functions", "OOP", "Libraries"],
                "course_id": "CS101"
            }
        ]
        
        for note in sample_notes:
            result = client.save_note(note)
            if result and not result.get("error"):
                print(f"  ✅ Created note: {note['title']}")
            else:
                print(f"  ❌ Failed to create note: {note['title']}")
        
        # Seed sample engagement events
        print("\n📊 Seeding engagement events...")
        
        sample_events = [
            {
                "student_id": "student_001",
                "event_type": "question_asked",
                "session_id": "session_001",
                "metadata": {"question": "What is machine learning?"}
            },
            {
                "student_id": "student_001",
                "event_type": "note_viewed",
                "session_id": "session_001",
                "metadata": {"note_id": sample_notes[0]["note_id"]}
            },
            {
                "student_id": "student_001",
                "event_type": "quiz_taken",
                "session_id": "session_001",
                "metadata": {"quiz_id": "quiz_001", "score": 85}
            }
        ]
        
        for event in sample_events:
            result = client.save_engagement_event(event)
            if result and not result.get("error"):
                print(f"  ✅ Logged event: {event['event_type']}")
            else:
                print(f"  ❌ Failed to log event: {event['event_type']}")
        
        # Seed sample quiz
        print("\n📊 Seeding sample quiz...")
        
        sample_quiz = {
            "quiz_id": str(uuid.uuid4()),
            "topic": "Python Fundamentals",
            "questions": [
                {
                    "type": "mcq",
                    "question": "What is Python?",
                    "options": ["A) A snake", "B) A programming language", "C) A framework", "D) A database"],
                    "correct_answer": "B",
                    "explanation": "Python is a high-level programming language",
                    "points": 1
                },
                {
                    "type": "fill_blank",
                    "question": "Python uses _____ typing.",
                    "correct_answer": "dynamic",
                    "explanation": "Python determines variable types at runtime",
                    "points": 1
                }
            ],
            "total_points": 2,
            "estimated_time": 5,
            "difficulty": "easy",
            "course_id": "CS101"
        }
        
        result = client.save_assignment(sample_quiz)
        if result and not result.get("error"):
            print(f"  ✅ Created quiz: {sample_quiz['topic']}")
        else:
            print(f"  ❌ Failed to create quiz")
        
        # Seed session summary
        print("\n📋 Seeding session summary...")
        
        sample_summary = {
            "session_id": "session_001",
            "topics_covered": ["Machine Learning Basics", "Python Introduction"],
            "key_takeaways": ["ML learns from data", "Python is versatile"],
            "questions_asked": 5,
            "engagement_score": 85.5,
            "action_items": ["Review ML concepts", "Practice Python"],
            "duration_minutes": 45
        }
        
        result = client.save_session_summary(sample_summary)
        if result and not result.get("error"):
            print(f"  ✅ Created session summary")
        else:
            print(f"  ❌ Failed to create session summary")
        
        print("\n" + "=" * 60)
        print("  ✅ DATABASE SEEDING COMPLETE")
        print("=" * 60)
        print("\nSample data has been added to your Supabase database!")
        
    except Exception as e:
        print(f"\n❌ Error seeding database: {e}")
        print("\nMake sure:")
        print("  1. Supabase project is set up")
        print("  2. SQL schema has been run")
        print("  3. .env file has correct Supabase credentials")


if __name__ == "__main__":
    seed_database()
