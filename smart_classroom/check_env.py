"""
Quick diagnostic script to check if environment variables are loading correctly.
"""
import os
from pathlib import Path

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent))

from backend.config.settings import settings

print("=" * 60)
print("Environment Variable Diagnostic")
print("=" * 60)

# Check .env file location
env_path = Path(__file__).parent / ".env"
print(f"\n.env file exists: {env_path.exists()}")
print(f".env file path: {env_path}")

# Check raw environment variable
print(f"\nRaw API_TOKEN from os.getenv: {os.getenv('API_TOKEN')}")

# Check settings object
print(f"\nSettings api_token: {settings.api_token}")
print(f"Settings groq_api_key: {settings.groq_api_key[:20]}..." if settings.groq_api_key else "Settings groq_api_key: None")
print(f"Settings supabase_url: {settings.supabase_url}")

print("\n" + "=" * 60)
print("If API_TOKEN shows 'default-dev-token', the .env is loading correctly")
print("=" * 60)
