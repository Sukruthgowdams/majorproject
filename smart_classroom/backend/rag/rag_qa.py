"""
RAG-based Question Answering system.
Loads FAISS index and provides retrieval-augmented generation.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path

from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from groq import Groq
import json

from backend.config.settings import settings


class RAGQuestionAnswering:
    """RAG-based question answering system."""
    
    def __init__(self, use_langchain: bool = True):
        """Initialize the RAG QA system.
        
        Args:
            use_langchain: Whether to use LangChain enhancement (default: True)
        """
        self.vector_store = None
        self.qa_chain = None
        self.embeddings = None
        self.llm = None
        self.langchain_rag = None
        self.use_langchain = use_langchain
        
        self._initialize()
    
    def _initialize(self):
        """Initialize embeddings, vector store, and QA chain."""
        # Initialize embeddings
        print("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="nomic-ai/nomic-embed-text-v1",
            model_kwargs={'device': 'cpu', 'trust_remote_code': True}
        )
        
        # Load vector store
        self._load_vector_store()
        
        # Initialize LLM
        self._initialize_llm()
        
        # Create QA chain
        if self.vector_store and self.llm:
            self._create_qa_chain()
        
        # Initialize LangChain RAG if enabled
        if self.use_langchain and self.vector_store and self.embeddings:
            try:
                from backend.langchain.rag_chain import get_langchain_rag
                self.langchain_rag = get_langchain_rag(self.vector_store, self.embeddings)
            except Exception as e:
                print(f"[WARN] LangChain RAG not available: {e}")
                self.use_langchain = False
    
    def _load_vector_store(self):
        """Load FAISS vector store from disk."""
        index_path = Path(settings.faiss_index_path)
        
        if not index_path.exists():
            print(f"[WARN] FAISS index not found at {index_path}")
            print("Please run: python backend/rag/ingest.py --source data/course_materials")
            return
        
        try:
            print(f"Loading FAISS index from {index_path}...")
            self.vector_store = FAISS.load_local(
                str(index_path),
                self.embeddings
            )

            print("SUCCESS: Vector store loaded successfully")
        except Exception as e:
            print(f"Error loading vector store: {e}")
    
    def _initialize_llm(self):
        """Initialize the LLM (Groq or OpenAI)."""
        try:
            if settings.groq_api_key:
                print("Initializing Groq LLM...")
                self.llm = Groq(api_key=settings.groq_api_key)
                print("SUCCESS: Groq LLM initialized")
            else:
                print("[WARN] No Groq API key configured")
        except Exception as e:
            print(f"Error initializing LLM: {e}")
    
    def _create_qa_chain(self):
        """Create the prompt template for RAG."""
        # We don't need LangChain chains anymore, just prepare the system
        print("SUCCESS: RAG system ready for question answering")
    
    def answer_question(
        self,
        question: str,
        context: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Answer a question using RAG.
        
        Args:
            question: The question to answer
            context: Optional additional context
            
        Returns:
            Dictionary containing answer, sources, and confidence
        """
        if not self.llm or not self.vector_store:
            return {
                "success": False,
                "error": "RAG system not initialized. Please check configuration and vector store.",
                "answer": "I'm unable to answer questions at the moment. The system needs to be configured.",
                "sources": [],
                "confidence": 0.0
            }
        
        # Use LangChain RAG if available and context suggests conversation
        if self.langchain_rag and context and "Previous conversation" in context:
            # This is a conversational query, use LangChain for better context handling
            return self.langchain_rag.answer_simple(question, context)
        
        try:
            # Enhance question with context if provided
            enhanced_question = question
            if context:
                enhanced_question = f"Context: {context}\n\nQuestion: {question}"
            
            # Retrieve relevant documents from vector store
            docs = self.vector_store.similarity_search(enhanced_question, k=4)
            
            # Extract source information
            sources = []
            context_text = ""
            for doc in docs:
                source_info = {
                    "content": doc.page_content[:200] + "...",  # First 200 chars
                    "metadata": doc.metadata
                }
                sources.append(source_info)
                context_text += doc.page_content + "\n\n"
            
            # Build prompt for Groq
            prompt = f"""You are an intelligent AI teaching assistant for a classroom management system.
Use the following pieces of context to answer the question at the end.
If you don't know the answer based on the context, say so clearly - don't make up information.
Provide detailed, educational answers that help students learn.

Context:
{context_text}

Question: {question}

Detailed Answer:"""
            
            # Call Groq API using the pattern from playground
            completion = self.llm.chat.completions.create(
                model=settings.llm_model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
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
            
            # Calculate confidence (simple heuristic based on source count)
            confidence = min(len(sources) * 0.25, 1.0)
            
            return {
                "success": True,
                "answer": answer,
                "sources": sources,
                "confidence": confidence,
                "question": question
            }
        
        except Exception as e:
            print(f"Error answering question: {e}")
            import traceback
            traceback.print_exc()
            return {
                "success": False,
                "error": str(e),
                "answer": "I encountered an error while processing your question.",
                "sources": [],
                "confidence": 0.0
            }
    
    def similarity_search(self, query: str, k: int = 4) -> List[Dict[str, Any]]:
        """
        Perform similarity search without QA.
        
        Args:
            query: Search query
            k: Number of results to return
            
        Returns:
            List of relevant documents
        """
        if not self.vector_store:
            return []
        
        try:
            docs = self.vector_store.similarity_search(query, k=k)
            
            results = []
            for doc in docs:
                results.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata
                })
            
            return results
        
        except Exception as e:
            print(f"Error in similarity search: {e}")
            return []


# Global RAG QA instance
_rag_qa: Optional[RAGQuestionAnswering] = None


def get_rag_qa() -> RAGQuestionAnswering:
    """Get or create the global RAG QA instance."""
    global _rag_qa
    
    if _rag_qa is None:
        _rag_qa = RAGQuestionAnswering()
    
    return _rag_qa


# Convenience function
def answer_question(question: str, context: Optional[str] = None) -> Dict[str, Any]:
    """
    Convenience function to answer a question.
    
    Args:
        question: The question to answer
        context: Optional additional context
        
    Returns:
        Dictionary with answer, sources, and confidence
    """
    rag_qa = get_rag_qa()
    return rag_qa.answer_question(question, context)
