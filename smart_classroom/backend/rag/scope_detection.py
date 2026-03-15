"""
Enhanced RAG with scope detection.
Drop-in replacement for existing answer_question method.
"""

from typing import Dict, Any, Optional
from backend.config.settings import settings


def answer_question_with_scope_detection(
    vector_store,
    llm,
    question: str,
    context: Optional[str] = None,
    relevance_threshold: float = 1.2
) -> Dict[str, Any]:
    """
    Answer a question with automatic scope detection.
    
    Args:
        vector_store: FAISS vector store
        llm: Groq LLM instance
        question: The question to answer
        context: Optional additional context
        relevance_threshold: Threshold for determining if question is in-scope
        
    Returns:
        Dictionary with answer, sources, confidence, and scope indicator
    """
    try:
        # Enhance question with context if provided
        enhanced_question = question
        if context:
            enhanced_question = f"Context: {context}\n\nQuestion: {question}"
        
        # Retrieve relevant documents WITH SCORES
        docs_and_scores = vector_store.similarity_search_with_score(enhanced_question, k=4)
        
        # Check relevance - lower scores = more similar in FAISS
        is_in_scope = True
        best_score = 999.0
        
        if docs_and_scores:
            best_score = docs_and_scores[0][1]
            is_in_scope = best_score < relevance_threshold
            print(f"[INFO] Relevance check: score={best_score:.3f}, threshold={relevance_threshold}, in_scope={is_in_scope}")
        
        # Extract source information
        sources = []
        context_text = ""
        for doc, score in docs_and_scores:
            source_info = {
                "content": doc.page_content[:200] + "...",
                "metadata": doc.metadata,
                "relevance_score": float(score)
            }
            sources.append(source_info)
            context_text += doc.page_content + "\n\n"
        
        # Build prompt based on scope
        if is_in_scope:
            prompt = f"""You are an intelligent AI teaching assistant for a classroom management system.
You have access to course materials as reference context below. Use them to inform your answer, 
but DO NOT simply copy or list everything from the context. Instead:

1. Give a concise, focused answer that directly addresses the student's specific question
2. Synthesize the information in your own words - explain concepts, don't just list them
3. Keep your answer to 2-4 paragraphs unless a longer answer is truly needed
4. Use examples and analogies to make concepts easier to understand
5. If the question is specific, answer only what was asked - don't dump all related information

Reference Context:
{context_text}

Student's Question: {question}

Concise, Helpful Answer:"""
        else:
            prompt = f"""You are an intelligent AI teaching assistant for a classroom management system.

The question appears to be outside the scope of the available course materials.

Question: {question}

Instructions:
1. Start your response with: "Note: This topic is outside the current course materials, but here's some general knowledge:"
2. Provide a concise, helpful answer using your general knowledge (2-3 paragraphs max)
3. Be accurate and educational

Answer:"""
        
        # Call Groq API
        completion = llm.chat.completions.create(
            model=settings.llm_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=settings.llm_temperature,
            max_tokens=settings.max_tokens,
            top_p=1,
            stream=True,
            stop=None
        )
        
        # Collect streaming response
        answer = ""
        for chunk in completion:
            if chunk.choices[0].delta.content:
                answer += chunk.choices[0].delta.content
        
        # Calculate confidence
        confidence = min(len(sources) * 0.25, 1.0) if is_in_scope else 0.3
        
        return {
            "success": True,
            "answer": answer,
            "sources": sources,
            "confidence": confidence,
            "question": question,
            "in_scope": is_in_scope,
            "relevance_score": best_score
        }
    
    except Exception as e:
        print(f"Error in scope-aware RAG: {e}")
        import traceback
        traceback.print_exc()
        return {
            "success": False,
            "error": str(e),
            "answer": "I encountered an error while processing your question.",
            "sources": [],
            "confidence": 0.0,
            "in_scope": False
        }