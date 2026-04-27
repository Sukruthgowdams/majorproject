"""
Configuration settings for Smart Classroom Management System.
Loads environment variables and provides centralized configuration.
"""

from pydantic_settings import BaseSettings
from typing import Optional
import os
from pathlib import Path


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # API Keys
    openai_api_key: Optional[str] = None
    groq_api_key: Optional[str] = None
    
    # Supabase Configuration
    supabase_url: Optional[str] = None
    supabase_key: Optional[str] = None
    supabase_anon_key: Optional[str] = None
    
    # API Security
    api_token: str = "default-dev-token"
    
    # JWT Configuration
    jwt_secret_key: str = "smart-classroom-jwt-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24
    
    # Application Settings
    environment: str = "development"
    debug: bool = True
    log_level: str = "INFO"
    
    # RAG Configuration
    chunk_size: int = 800
    chunk_overlap: int = 100
    embedding_model: str = "nomic-embed-text"
    llm_model: str = "llama-3.3-70b-versatile"
    llm_temperature: float = 0.7
    max_tokens: int = 2048
    
    # Vector Store
    faiss_index_path: str = "embeddings/faiss_index"
    vector_dimension: int = 768
    
    # Backend Configuration
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    
    # Frontend Configuration
    frontend_host: str = "localhost"
    frontend_port: int = 8501
    
    # Paths
    base_dir: Path = Path(__file__).parent.parent.parent
    data_dir: Path = base_dir / "data" / "course_materials"
    embeddings_dir: Path = base_dir / "embeddings"
    
    class Config:
        # Use absolute path to .env file relative to project root
        env_file = str(Path(__file__).parent.parent.parent / ".env")
        env_file_encoding = "utf-8"
        case_sensitive = False


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get the global settings instance."""
    return settings


def validate_api_keys():
    """Validate that required API keys are present."""
    errors = []
    
    if not settings.groq_api_key and not settings.openai_api_key:
        errors.append("Either GROQ_API_KEY or OPENAI_API_KEY must be set")
    
    if not settings.supabase_url:
        errors.append("SUPABASE_URL must be set")
    
    if not settings.supabase_key:
        errors.append("SUPABASE_KEY must be set")
    
    if errors:
        raise ValueError(f"Configuration errors: {', '.join(errors)}")
    
    return True


def ensure_directories():
    """Ensure required directories exist."""
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    settings.embeddings_dir.mkdir(parents=True, exist_ok=True)
    
    # Create FAISS index directory
    faiss_path = Path(settings.faiss_index_path)
    faiss_path.parent.mkdir(parents=True, exist_ok=True)


# Initialize directories on import
ensure_directories()
