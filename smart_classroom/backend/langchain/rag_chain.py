"""
LangChain-enhanced RAG system with conversational retrieval.
Provides better context handling and source attribution.
"""

from typing import Dict, Any, List, Optional
from langchain.chains import ConversationalRetrievalChain
from langchain_groq import ChatGroq
from langchain.prompts import ChatPromptTemplate, SystemMessagePromptTemplate, HumanMessagePromptTemplate
from langchain.schema import Document

from backend.config.settings import settings
from backend.langchain.memory import get_conversation_memory


class LangChainRAG:
    """Enhanced RAG system using LangChain's ConversationalRetrievalChain."""
    
    def __init__(self, vectorstore, embeddings):
        """
        Initialize LangChain RAG.
        
        Args:
            vectorstore: FAISS vectorstore instance
            embeddings: Embeddings model instance
        """
        self.vectorstore = vectorstore
        self.embeddings = embeddings
        
        # Initialize Groq LLM with LangChain
        self.llm = ChatGroq(
            groq_api_key=settings.groq_api_key,
            model_name=settings.llm_model,
            temperature=0.7,
            max_tokens=settings.max_tokens
        )
        
        # Create custom prompt for RAG
        self.qa_prompt = self._create_qa_prompt()
        
        print("SUCCESS: LangChain RAG initialized")
    
    def _create_qa_prompt(self) -> ChatPromptTemplate:
        """Create a structured prompt template for RAG."""
        system_template = """You are an expert educational AI assistant for a Smart Classroom system.
Use the following pieces of context to answer the student's question accurately and comprehensively.

If you don't know the answer based on the provided context, say so honestly.
Always cite the sources you used by mentioning them in your answer.

Context:
{context}

Chat History:
{chat_history}
"""
        
        human_template = """Question: {question}

Please provide a detailed, educational answer based on the context above."""
        
        messages = [
            SystemMessagePromptTemplate.from_template(system_template),
            HumanMessagePromptTemplate.from_template(human_template)
        ]
        
        return ChatPromptTemplate.from_messages(messages)
    
    def answer_with_conversation(
        self, 
        question: str, 
        session_id: Optional[str] = None,
        k: int = 4
    ) -> Dict[str, Any]:
        """
        Answer a question using conversational retrieval.
        
        Args:
            question: The question to answer
            session_id: Session ID for conversation memory
            k: Number of documents to retrieve
            
        Returns:
            Dictionary with answer, sources, and metadata
        """
        try:
            # Get conversation memory for this session
            memory = None
            if session_id:
                memory_instance = get_conversation_memory()
                memory = memory_instance.get_langchain_memory(session_id)
            
            # Create conversational retrieval chain
            qa_chain = ConversationalRetrievalChain.from_llm(
                llm=self.llm,
                retriever=self.vectorstore.as_retriever(
                    search_kwargs={"k": k}
                ),
                return_source_documents=True,
                combine_docs_chain_kwargs={"prompt": self.qa_prompt},
                verbose=False
            )
            
            # Get chat history from memory
            chat_history = []
            if memory:
                history_messages = memory.chat_memory.messages
                # Convert to tuples of (question, answer)
                for i in range(0, len(history_messages) - 1, 2):
                    if i + 1 < len(history_messages):
                        chat_history.append((
                            history_messages[i].content,
                            history_messages[i + 1].content
                        ))
            
            # Run the chain
            result = qa_chain({
                "question": question,
                "chat_history": chat_history
            })
            
            # Extract and format sources
            sources = []
            for doc in result.get("source_documents", []):
                sources.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata
                })
            
            # Save to conversation memory if session_id provided
            if session_id and memory:
                memory_instance.save_conversation(
                    session_id,
                    question,
                    result['answer']
                )
            
            return {
                "success": True,
                "answer": result['answer'],
                "sources": sources,
                "confidence": 0.9  # LangChain doesn't provide confidence scores by default
            }
        
        except Exception as e:
            print(f"Error in LangChain RAG: {e}")
            import traceback
            traceback.print_exc()
            
            return {
                "success": False,
                "answer": f"I encountered an error while processing your question: {str(e)}",
                "sources": [],
                "confidence": 0.0
            }
    
    def answer_simple(self, question: str, context: Optional[str] = None, k: int = 4) -> Dict[str, Any]:
        """
        Answer a question without conversation memory (backward compatible).
        
        Args:
            question: The question to answer
            context: Optional additional context
            k: Number of documents to retrieve
            
        Returns:
            Dictionary with answer, sources, and metadata
        """
        try:
            # Retrieve relevant documents
            docs = self.vectorstore.similarity_search(question, k=k)
            
            # Build context from documents
            context_parts = [doc.page_content for doc in docs]
            if context:
                context_parts.append(f"Additional context: {context}")
            
            full_context = "\n\n".join(context_parts)
            
            # Create prompt
            prompt = f"""You are an expert educational AI assistant.
Use the following context to answer the question accurately.

Context:
{full_context}

Question: {question}

Please provide a detailed, educational answer:"""
            
            # Get answer from LLM
            response = self.llm.invoke(prompt)
            answer = response.content if hasattr(response, 'content') else str(response)
            
            # Format sources
            sources = [{
                "content": doc.page_content,
                "metadata": doc.metadata
            } for doc in docs]
            
            return {
                "success": True,
                "answer": answer,
                "sources": sources,
                "confidence": 0.85
            }
        
        except Exception as e:
            print(f"Error in simple RAG: {e}")
            return {
                "success": False,
                "answer": f"Error: {str(e)}",
                "sources": [],
                "confidence": 0.0
            }


# Global instance
_langchain_rag: Optional[LangChainRAG] = None


def get_langchain_rag(vectorstore, embeddings) -> LangChainRAG:
    """Get or create the global LangChain RAG instance."""
    global _langchain_rag
    
    if _langchain_rag is None:
        _langchain_rag = LangChainRAG(vectorstore, embeddings)
    
    return _langchain_rag
