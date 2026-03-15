"""
Quizzes page for Smart Classroom.
Generate and take interactive quizzes/assessments.
"""

import streamlit as st
import requests
import json


def make_api_request(endpoint: str, method: str = "GET", data: dict = None):
    """Make API request to backend."""
    api_base = st.session_state.get("api_base_url", "http://localhost:8000/api/v1")
    api_token = st.session_state.get("api_token", "default-dev-token")
    
    url = f"{api_base}/{endpoint.lstrip('/')}"
    headers = {"x-api-token": api_token}
    
    try:
        if method == "POST":
            response = requests.post(url, json=data, headers=headers, timeout=120)
        else:
            response = requests.get(url, headers=headers, timeout=30)
        
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


def render_quizzes():
    """Render the quizzes page."""
    st.markdown("## 📊 Quiz Generator")
    
    tab1, tab2 = st.tabs(["✨ Generate Quiz", "📚 View Quizzes"])
    
    # Generate Quiz Tab
    with tab1:
        st.markdown("### Create a Custom Quiz")
        
        st.markdown("""
        Our AI will generate a customized quiz on any topic with various question types!
        """)
        
        # Quiz generation form
        with st.form("quiz_form"):
            topic = st.text_input(
                "Quiz Topic",
                placeholder="e.g., Python Programming, Machine Learning, Data Structures",
                help="What topic should the quiz cover?"
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                num_questions = st.slider(
                    "Number of Questions",
                    min_value=1,
                    max_value=20,
                    value=5,
                    help="How many questions should the quiz have?"
                )
            
            with col2:
                difficulty = st.select_slider(
                    "Difficulty Level",
                    options=["easy", "medium", "hard"],
                    value="medium"
                )
            
            st.markdown("**Question Types:**")
            col1, col2, col3 = st.columns(3)
            
            with col1:
                include_mcq = st.checkbox("Multiple Choice", value=True)
            with col2:
                include_fill = st.checkbox("Fill in the Blank", value=True)
            with col3:
                include_short = st.checkbox("Short Answer", value=True)
            
            submit = st.form_submit_button("🎯 Generate Quiz", type="primary", use_container_width=True)
        
        # Handle quiz generation
        if submit:
            if not topic:
                st.error("Please provide a topic for the quiz!")
            else:
                # Build question types list
                question_types = []
                if include_mcq:
                    question_types.append("mcq")
                if include_fill:
                    question_types.append("fill_blank")
                if include_short:
                    question_types.append("short_answer")
                
                if not question_types:
                    st.error("Please select at least one question type!")
                else:
                    with st.spinner("Generating quiz... This may take a moment."):
                        response = make_api_request(
                            "generate_quiz",
                            method="POST",
                            data={
                                "topic": topic,
                                "num_questions": num_questions,
                                "difficulty": difficulty,
                                "question_types": question_types,
                                "material_id": None
                            }
                        )
                        
                        if response.get("success"):
                            st.success("Quiz generated successfully!")
                            quiz_data = response.get("data", {})
                            # Store quiz in session state for interactive use
                            st.session_state["current_quiz"] = quiz_data
                            st.session_state["quiz_submitted"] = False
                            st.session_state["quiz_answers"] = {}
                            st.balloons()
                        else:
                            st.error(f"Error: {response.get('error', 'Failed to generate quiz')}")
        
        # Display current quiz interactively
        if "current_quiz" in st.session_state and st.session_state["current_quiz"]:
            display_interactive_quiz(st.session_state["current_quiz"], prefix="gen")
    
    # View Quizzes Tab
    with tab2:
        st.markdown("### Your Quizzes")
        
        with st.spinner("Loading quizzes..."):
            response = make_api_request("quizzes")
        
        if response.get("success"):
            quizzes = response.get("quizzes", [])
            
            if quizzes:
                st.success(f"Found {len(quizzes)} quizzes")
                
                for q_idx, quiz in enumerate(quizzes):
                    with st.expander(f"📊 {quiz.get('topic', 'Untitled Quiz')} - {quiz.get('difficulty', 'medium').title()}"):
                        try:
                            questions = json.loads(quiz.get('questions', '[]'))
                        except:
                            questions = quiz.get('questions', [])
                        
                        quiz_info = {
                            "quiz_id": quiz.get('quiz_id'),
                            "topic": quiz.get('topic'),
                            "questions": questions,
                            "total_points": quiz.get('total_points'),
                            "estimated_time": quiz.get('estimated_time'),
                            "difficulty": quiz.get('difficulty')
                        }
                        
                        display_interactive_quiz(quiz_info, prefix=f"saved_{q_idx}")
            else:
                st.info("No quizzes found. Generate your first quiz using the 'Generate Quiz' tab!")
        else:
            st.error(f"Error loading quizzes: {response.get('error', 'Unknown error')}")


def display_interactive_quiz(quiz_data: dict, prefix: str = "quiz"):
    """Display a quiz with interactive clickable options and result feedback."""
    topic = quiz_data.get('topic', 'Quiz')
    questions = quiz_data.get('questions', [])
    
    st.markdown(f"### 📝 {topic}")
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Questions", len(questions))
    with col2:
        st.metric("Total Points", quiz_data.get('total_points', 0))
    with col3:
        st.metric("Est. Time", f"{quiz_data.get('estimated_time', 0)} min")
    
    st.markdown("---")
    
    # Initialize answer tracking in session state
    answers_key = f"{prefix}_answers"
    submitted_key = f"{prefix}_submitted"
    
    if answers_key not in st.session_state:
        st.session_state[answers_key] = {}
    if submitted_key not in st.session_state:
        st.session_state[submitted_key] = False
    
    submitted = st.session_state[submitted_key]
    
    for i, question in enumerate(questions):
        q_type = question.get('type', 'unknown')
        q_key = f"{prefix}_q{i}"
        
        st.markdown(f"**Question {i + 1}** ({question.get('points', 1)} point{'s' if question.get('points', 1) > 1 else ''})")
        st.markdown(f"_{question.get('question', '')}_")
        
        if q_type == "mcq":
            options = question.get('options', [])
            correct = question.get('correct_answer', '')
            
            if options:
                # Radio buttons for MCQ options
                selected = st.radio(
                    "Select your answer:",
                    options,
                    key=q_key,
                    index=None if not submitted else (options.index(st.session_state.get(q_key, options[0])) if st.session_state.get(q_key) in options else 0),
                    disabled=submitted,
                    label_visibility="collapsed"
                )
                
                st.session_state[answers_key][i] = selected
                
                # Show result after submission
                if submitted and selected:
                    # Check if the selected answer matches the correct one
                    is_correct = (selected == correct) or (correct in selected) or (selected in correct)
                    if is_correct:
                        st.success(f"✅ Correct! {question.get('explanation', '')}")
                    else:
                        st.error(f"❌ Incorrect. The correct answer is: **{correct}**")
                        if question.get('explanation'):
                            st.info(f"💡 {question['explanation']}")
        
        elif q_type == "fill_blank":
            correct = question.get('correct_answer', '')
            
            user_answer = st.text_input(
                "Your answer:",
                key=q_key,
                disabled=submitted,
                label_visibility="collapsed",
                placeholder="Type your answer here..."
            )
            
            st.session_state[answers_key][i] = user_answer
            
            if submitted and user_answer:
                if user_answer.strip().lower() == correct.strip().lower():
                    st.success(f"✅ Correct! {question.get('explanation', '')}")
                else:
                    st.error(f"❌ Incorrect. The correct answer is: **{correct}**")
                    if question.get('explanation'):
                        st.info(f"💡 {question['explanation']}")
        
        elif q_type == "short_answer":
            user_answer = st.text_area(
                "Your answer:",
                key=q_key,
                disabled=submitted,
                label_visibility="collapsed",
                placeholder="Write your answer here...",
                height=100
            )
            
            st.session_state[answers_key][i] = user_answer
            
            if submitted:
                eval_key = f"{prefix}_eval_{i}"
                evaluation = st.session_state.get(eval_key)
                if evaluation and evaluation.get("success"):
                    ai_score = evaluation.get("score", 0)
                    is_correct = evaluation.get("is_correct", False)
                    feedback = evaluation.get("feedback", "")
                    if ai_score >= 80:
                        st.success(f"✅ **Score: {ai_score}/100** — {feedback}")
                    elif ai_score >= 50:
                        st.warning(f"⚠️ **Score: {ai_score}/100** — {feedback}")
                    else:
                        st.error(f"❌ **Score: {ai_score}/100** — {feedback}")
                elif evaluation and not evaluation.get("success"):
                    st.error(f"⚠️ Evaluation error: {evaluation.get('feedback', 'Unknown error')}")
                elif not user_answer:
                    st.info("📝 No answer provided.")
                else:
                    st.info("⏳ Evaluating...")
        
        st.markdown("---")
    
    # Submit / Reset buttons
    if not submitted:
        if st.button("📩 Submit Quiz", key=f"{prefix}_submit", type="primary", use_container_width=True):
            st.session_state[submitted_key] = True
            
            # Evaluate short answer questions via AI
            for i, question in enumerate(questions):
                if question.get('type') == 'short_answer':
                    user_ans = st.session_state[answers_key].get(i, '')
                    sample = question.get('sample_answer', question.get('correct_answer', ''))
                    eval_key = f"{prefix}_eval_{i}"
                    if user_ans and sample:
                        with st.spinner(f"🤖 AI is evaluating Question {i+1}..."):
                            eval_result = make_api_request(
                                "evaluate_short_answer",
                                method="POST",
                                data={
                                    "question": question.get('question', ''),
                                    "sample_answer": sample,
                                    "student_answer": user_ans
                                }
                            )
                            st.session_state[eval_key] = eval_result
                    else:
                        st.session_state[eval_key] = {
                            "success": True, "score": 0,
                            "is_correct": False, "feedback": "No answer provided."
                        }
            
            st.rerun()
    else:
        # Show score summary
        score = 0
        total = 0
        for i, question in enumerate(questions):
            q_type = question.get('type', '')
            points = question.get('points', 1)
            if q_type in ('mcq', 'fill_blank'):
                total += points
                answer = st.session_state[answers_key].get(i, '')
                correct = question.get('correct_answer', '')
                if answer and correct:
                    if q_type == 'mcq':
                        if (answer == correct) or (correct in answer) or (answer in correct):
                            score += points
                    elif q_type == 'fill_blank':
                        if answer.strip().lower() == correct.strip().lower():
                            score += points
            elif q_type == 'short_answer':
                total += points
                eval_key = f"{prefix}_eval_{i}"
                evaluation = st.session_state.get(eval_key, {})
                if evaluation.get('success'):
                    ai_score = evaluation.get('score', 0)
                    score += round(points * ai_score / 100, 1)
        
        if total > 0:
            pct = int((score / total) * 100)
            if pct >= 80:
                st.success(f"🎉 Great job! You scored **{score}/{total}** ({pct}%)")
            elif pct >= 50:
                st.warning(f"👍 Not bad! You scored **{score}/{total}** ({pct}%)")
            else:
                st.error(f"📚 Keep studying! You scored **{score}/{total}** ({pct}%)")
        
        if st.button("🔄 Retake Quiz", key=f"{prefix}_reset", use_container_width=True):
            st.session_state[submitted_key] = False
            st.session_state[answers_key] = {}
            # Clear individual answer keys
            for i in range(len(questions)):
                q_key = f"{prefix}_q{i}"
                if q_key in st.session_state:
                    del st.session_state[q_key]
            st.rerun()
