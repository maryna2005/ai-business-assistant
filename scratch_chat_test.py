from src.ai_assistant import ask_business_question

questions = [
    "Why did revenue decrease?",
    "Which products should we discontinue?",
    "What should management prioritize next month?",
]

for q in questions:
    print(f"Q: {q}")
    result = ask_business_question(q)
    print(f"[{result['source']}] {result['answer']}\n")