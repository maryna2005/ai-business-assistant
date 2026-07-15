from src.ai_assistant import generate_executive_summary

result = generate_executive_summary()

print(f"Source: {result['source']}")
if result["error"]:
    print(f"Error: {result['error']}")
print("\n--- Executive Summary ---\n")
print(result["summary"])