"""
Test script to verify Groq API integration.
"""

from groq import Groq
from backend.config.settings import settings

def test_groq_api():
    """Test the native Groq API client."""
    
    print("=" * 60)
    print("Testing Groq API Integration")
    print("=" * 60)
    
    # Check if API key is configured
    if not settings.groq_api_key:
        print("❌ ERROR: GROQ_API_KEY not configured")
        print("Please set your GROQ_API_KEY in the .env file")
        return False
    
    try:
        print(f"✓ Groq API key found")
        print(f"✓ Model: {settings.llm_model}")
        
        # Initialize Groq client
        client = Groq(api_key=settings.groq_api_key)
        print("✓ Groq client initialized")
        
        # Test a simple completion
        print("\nTesting streaming completion...")
        completion = client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {
                    "role": "user",
                    "content": "Say 'Hello, Smart Classroom!' in 5 words or less."
                }
            ],
            temperature=1,
            max_tokens=1024,
            top_p=1,
            stream=True,
            stop=None
        )
        
        # Collect response
        response = ""
        print("Response: ", end="", flush=True)
        for chunk in completion:
            if chunk.choices[0].delta.content:
                content = chunk.choices[0].delta.content
                response += content
                print(content, end="", flush=True)
        
        print("\n")
        
        if response:
            print("✅ SUCCESS! Groq API is working correctly")
            print(f"✅ Received response: {response.strip()}")
            return True
        else:
            print("❌ ERROR: No response received from Groq")
            return False
        
    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = test_groq_api()
    if success:
        print("\n" + "=" * 60)
        print("All tests passed! You can now use the Smart Classroom app.")
        print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("Tests failed. Please check your configuration.")
        print("=" * 60)
