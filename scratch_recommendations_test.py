from src.recommendations import generate_all_recommendations

recommendations = generate_all_recommendations()

print(f"Generated {len(recommendations)} recommendation(s):\n")
for i, rec in enumerate(recommendations, start=1):
    print(f"{i}. [{rec['severity']}] {rec['message']}")
    print(f"   (rule: {rec['rule']})\n")