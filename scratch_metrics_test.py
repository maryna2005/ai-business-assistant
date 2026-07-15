import pandas as pd
pd.set_option("display.width", 200)
pd.set_option("display.max_columns", None)

from src.metrics import abc_analysis, competitor_price_comparison

print("=== ABC Analysis ===")
abc_result = abc_analysis()
print(abc_result)
print("\nClass counts:")
print(abc_result["abc_class"].value_counts())

print("\n=== Competitor Price Comparison ===")
print(competitor_price_comparison())