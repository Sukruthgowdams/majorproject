"""
Document ingestion pipeline for RAG system.
Chunks documents, generates embeddings, and builds FAISS index.

Usage:
    python ingest.py --source data/course_materials
    python ingest.py --file path/to/document.pdf
"""

import os
import argparse
from pathlib import Path
from typing import List, Dict, Any
from tqdm import tqdm
import pickle

# Document loaders
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    TextLoader,
    PyPDFLoader,
    Docx2txtLoader,
    DirectoryLoader
)
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from langchain.schema import Document

from backend.config.settings import settings


class DocumentIngestion:
    """Handles document ingestion and vector store creation."""
    
    def __init__(self):
        """Initialize the ingestion pipeline."""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.chunk_size,
            chunk_overlap=settings.chunk_overlap,
            length_function=len,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        
        # Initialize embeddings model
        print("Loading embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="nomic-ai/nomic-embed-text-v1",
            model_kwargs={'device': 'cpu', 'trust_remote_code': True}
        )
        
        self.vector_store = None
    
    def load_document(self, file_path: str) -> List[Document]:
        """
        Load a single document based on file extension.
        
        Args:
            file_path: Path to the document
            
        Returns:
            List of LangChain Document objects
        """
        file_path = Path(file_path)
        
        if not file_path.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        extension = file_path.suffix.lower()
        
        try:
            if extension == '.pdf':
                loader = PyPDFLoader(str(file_path))
            elif extension == '.docx':
                loader = Docx2txtLoader(str(file_path))
            elif extension in ['.txt', '.md']:
                loader = TextLoader(str(file_path))
            else:
                raise ValueError(f"Unsupported file type: {extension}")
            
            documents = loader.load()
            print(f"Loaded {len(documents)} page(s) from {file_path.name}")
            return documents
        
        except Exception as e:
            print(f"Error loading {file_path}: {e}")
            return []
    
    def load_directory(self, directory_path: str) -> List[Document]:
        """
        Load all supported documents from a directory.
        
        Args:
            directory_path: Path to directory containing documents
            
        Returns:
            List of all loaded documents
        """
        directory_path = Path(directory_path)
        
        if not directory_path.exists():
            raise FileNotFoundError(f"Directory not found: {directory_path}")
        
        all_documents = []
        
        # Load different file types
        for pattern in ['**/*.txt', '**/*.pdf', '**/*.docx', '**/*.md']:
            files = list(directory_path.glob(pattern))
            
            for file_path in tqdm(files, desc=f"Loading {pattern}"):
                docs = self.load_document(str(file_path))
                all_documents.extend(docs)
        
        print(f"\nTotal documents loaded: {len(all_documents)}")
        return all_documents
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Split documents into chunks.
        
        Args:
            documents: List of documents to chunk
            
        Returns:
            List of chunked documents
        """
        print("Chunking documents...")
        chunks = self.text_splitter.split_documents(documents)
        print(f"Created {len(chunks)} chunks")
        return chunks
    
    def create_vector_store(self, chunks: List[Document]) -> FAISS:
        """
        Create FAISS vector store from document chunks.
        
        Args:
            chunks: List of document chunks
            
        Returns:
            FAISS vector store
        """
        print("Generating embeddings and building FAISS index...")
        
        # Create vector store
        vector_store = FAISS.from_documents(
            documents=chunks,
            embedding=self.embeddings
        )
        
        print(f"Vector store created with {len(chunks)} vectors")
        return vector_store
    
    def save_vector_store(self, vector_store: FAISS, path: str = None):
        """
        Save FAISS index to disk.
        
        Args:
            vector_store: FAISS vector store to save
            path: Optional custom path (defaults to settings.faiss_index_path)
        """
        save_path = path or settings.faiss_index_path
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        print(f"Saving vector store to {save_path}...")
        vector_store.save_local(str(save_path))
        print("Vector store saved successfully!")
    
    def ingest_from_directory(self, directory_path: str):
        """
        Complete ingestion pipeline from directory.
        
        Args:
            directory_path: Path to directory containing documents
        """
        # Load documents
        documents = self.load_directory(directory_path)
        
        if not documents:
            print("No documents found to ingest!")
            return
        
        # Chunk documents
        chunks = self.chunk_documents(documents)
        
        # Create vector store
        self.vector_store = self.create_vector_store(chunks)
        
        # Save to disk
        self.save_vector_store(self.vector_store)
        
        print("\nSUCCESS: Ingestion complete!")
    
    def ingest_from_file(self, file_path: str):
        """
        Ingest a single file.
        
        Args:
            file_path: Path to file
        """
        # Load document
        documents = self.load_document(file_path)
        
        if not documents:
            print("Failed to load document!")
            return
        
        # Chunk documents
        chunks = self.chunk_documents(documents)
        
        # Load existing vector store or create new one
        index_path = Path(settings.faiss_index_path)
        
        if index_path.exists():
            print("Loading existing vector store...")
            existing_store = FAISS.load_local(
                str(index_path),
                self.embeddings,
                allow_dangerous_deserialization=True
            )
            
            # Add new chunks
            print("Adding new chunks to existing index...")
            existing_store.add_documents(chunks)
            self.vector_store = existing_store
        else:
            # Create new vector store
            self.vector_store = self.create_vector_store(chunks)
        
        # Save updated vector store
        self.save_vector_store(self.vector_store)
        
        print("\nSUCCESS: File ingestion complete!")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="Ingest documents for RAG system")
    parser.add_argument(
        "--source",
        type=str,
        help="Directory containing course materials"
    )
    parser.add_argument(
        "--file",
        type=str,
        help="Single file to ingest"
    )
    parser.add_argument(
        "--index-path",
        type=str,
        default=settings.faiss_index_path,
        help="Path to save FAISS index"
    )
    
    args = parser.parse_args()
    
    if not args.source and not args.file:
        parser.error("Either --source or --file must be specified")
    
    # Update settings if custom path provided
    if args.index_path:
        settings.faiss_index_path = args.index_path
    
    # Run ingestion
    ingestion = DocumentIngestion()
    
    if args.source:
        ingestion.ingest_from_directory(args.source)
    elif args.file:
        ingestion.ingest_from_file(args.file)


if __name__ == "__main__":
    main()
