"""
Notes page for Smart Classroom.
View and generate structured notes from course materials.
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
        elif method == "DELETE":
            response = requests.delete(url, headers=headers, timeout=30)
        else:
            response = requests.get(url, headers=headers, timeout=30)
        
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"success": False, "error": str(e)}


def render_notes():
    """Render the notes page."""
    st.markdown("## 📝 Smart Notes")
    
    tab1, tab2 = st.tabs(["📚 View Notes", "✨ Generate Notes"])
    
    # View Notes Tab
    with tab1:
        st.markdown("### Your Notes")
        
        # Fetch notes from backend
        with st.spinner("Loading notes..."):
            response = make_api_request("notes")
        
        if response.get("success"):
            notes = response.get("notes", [])
            
            if notes:
                st.success(f"Found {len(notes)} notes")
                
                for idx, note in enumerate(notes):
                    note_id = note.get('note_id', '')
                    title = note.get('title', 'Untitled Note')
                    
                    with st.expander(f"📄 {title}"):
                        # Parse JSON fields
                        try:
                            sections = json.loads(note.get('sections', '[]'))
                            key_points = json.loads(note.get('key_points', '[]'))
                        except:
                            sections = []
                            key_points = []
                        
                        # Display summary
                        if note.get('summary'):
                            st.markdown("**Summary:**")
                            st.info(note['summary'])
                        
                        # Display sections
                        if sections:
                            st.markdown("**Content:**")
                            for section in sections:
                                st.markdown(f"### {section.get('heading', 'Section')}")
                                st.markdown(section.get('content', ''))
                                
                                if section.get('key_points'):
                                    st.markdown("**Key Points:**")
                                    for point in section['key_points']:
                                        st.markdown(f"- {point}")
                        
                        # Display key takeaways
                        if key_points:
                            st.markdown("**Key Takeaways:**")
                            for point in key_points:
                                st.markdown(f"- {point}")
                        
                        # Metadata
                        st.markdown("---")
                        col1, col2 = st.columns([3, 1])
                        with col1:
                            st.caption(f"Created: {note.get('created_at', 'Unknown')}")
                        with col2:
                            if st.button("🗑️ Delete", key=f"delete_note_{idx}_{note_id}", type="secondary"):
                                del_response = make_api_request(f"notes/{note_id}", method="DELETE")
                                if del_response.get("success"):
                                    st.success("Note deleted!")
                                    st.rerun()
                                else:
                                    st.error(f"Failed to delete: {del_response.get('error', 'Unknown error')}")
            else:
                st.info("No notes found. Generate your first note using the 'Generate Notes' tab!")
        else:
            st.error(f"Error loading notes: {response.get('error', 'Unknown error')}")
    
    # Generate Notes Tab
    with tab2:
        st.markdown("### Generate New Notes")
        
        st.markdown("""
        Provide course material content and our AI will generate structured, 
        comprehensive notes for you!
        """)
        
        # Input form
        with st.form("generate_notes_form"):
            content = st.text_area(
                "Course Material Content",
                placeholder="Paste your lecture notes, textbook content, or any learning material here...",
                height=200
            )
            
            col1, col2 = st.columns(2)
            
            with col1:
                style = st.selectbox(
                    "Note Style",
                    ["structured", "bullet", "detailed"],
                    help="Choose how you want your notes formatted"
                )
            
            with col2:
                include_summary = st.checkbox("Include Summary", value=True)
            
            submit = st.form_submit_button("✨ Generate Notes", type="primary", use_container_width=True)
        
        # Handle form submission
        if submit:
            if not content:
                st.error("Please provide some content to generate notes from!")
            else:
                with st.spinner("Generating notes... This may take a moment."):
                    response = make_api_request(
                        "generate_notes",
                        method="POST",
                        data={
                            "content": content,
                            "style": style,
                            "include_summary": include_summary,
                            "material_id": None
                        }
                    )
                    
                    if response.get("success"):
                        st.success("Notes generated successfully!")
                        
                        note_data = response.get("data", {})
                        
                        # Display generated notes
                        st.markdown("---")
                        st.markdown(f"## {note_data.get('title', 'Generated Notes')}")
                        
                        # Summary
                        if note_data.get('summary'):
                            st.markdown("### Summary")
                            st.info(note_data['summary'])
                        
                        # Sections
                        sections = note_data.get('sections', [])
                        if sections:
                            st.markdown("### Content")
                            for section in sections:
                                st.markdown(f"#### {section.get('heading', 'Section')}")
                                st.markdown(section.get('content', ''))
                                
                                if section.get('key_points'):
                                    st.markdown("**Key Points:**")
                                    for point in section['key_points']:
                                        st.markdown(f"- {point}")
                                
                                st.markdown("---")
                        
                        # Key takeaways
                        key_takeaways = note_data.get('key_takeaways', [])
                        if key_takeaways:
                            st.markdown("### Key Takeaways")
                            for takeaway in key_takeaways:
                                st.markdown(f"- {takeaway}")
                        
                        st.balloons()
                    else:
                        st.error(f"Error: {response.get('error', 'Failed to generate notes')}")
