import os
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

if api_key:
    # Only print the first few and last few characters, never the whole key,
    # even in a throwaway test script — good habit to build now.
    print(f"Key loaded successfully: {api_key[:7]}...{api_key[-4:]}")
else:
    print("No API key found. Check that .env exists and contains OPENAI_API_KEY=...")