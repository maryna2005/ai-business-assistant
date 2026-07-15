"""
Rule-based recommendation engine. Reads already-calculated business
metrics (never raw data) and applies deterministic if/then business
rules to produce a ranked list of recommendations. This runs BEFORE
any AI involvement (Phase 9) and works completely on its own.
"""

import pandas as pd

from src.metrics import (
    get_sales_with_products,
    monthly_revenue_trend,
    revenue_contribution_by_category,
    bottom_products,
    abc_analysis,
    competitor_price_comparison,
)


class Recommendation:
    """One recommendation: a short message, a severity level, and which
    rule produced it (useful for debugging and for showing 'why' later)."""

    def __init__(self, message: str, severity: str, rule: str):
        self.message = message
        self.severity = severity  # "High", "Medium", or "Low"
        self.rule = rule

    def to_dict(self) -> dict:
        return {"message": self.message, "severity": self.severity, "rule": self.rule}


# Used to sort recommendations so the most urgent ones appear first.
SEVERITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}


def rule_category_margin_review(sales_df: pd.DataFrame = None) -> list:
    """
    RULE 1: If a category's margin is below the overall average margin,
    AND that category's revenue trend is declining (comparing its most
    recent two months), recommend a pricing/cost review for it.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()

    recommendations = []

    # Margin per category
    by_category = sales_df.groupby("category").agg(
        revenue=("revenue", "sum"),
        profit=("profit", "sum"),
    ).reset_index()
    by_category["margin_pct"] = (by_category["profit"] / by_category["revenue"] * 100).round(2)

    overall_margin = (by_category["profit"].sum() / by_category["revenue"].sum() * 100)

    for _, row in by_category.iterrows():
        category = row["category"]
        category_margin = row["margin_pct"]

        if category_margin >= overall_margin:
            continue  # this category is fine on margin, skip it

        # Check if THIS category's revenue is declining month over month
        category_sales = sales_df[sales_df["category"] == category]
        trend = monthly_revenue_trend(category_sales)

        if len(trend) < 2:
            continue  # not enough months of data to judge a trend

        latest_two = trend.tail(2)["revenue"].values
        is_declining = latest_two[1] < latest_two[0]

        if is_declining:
            recommendations.append(Recommendation(
                message=(
                    f"'{category}' has a margin of {category_margin:.1f}% "
                    f"(below the overall average of {overall_margin:.1f}%) and revenue "
                    f"declined in the most recent month. Recommend reviewing pricing and costs."
                ),
                severity="High",
                rule="category_margin_review",
            ))

    return recommendations


def rule_promote_underperforming_high_margin(sales_df: pd.DataFrame = None) -> list:
    """
    RULE 2: If a product has above-average margin but is also in the
    "bottom products" list by revenue, recommend stronger promotion —
    it's a good product that isn't selling, not a bad product.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()

    recommendations = []

    by_product = sales_df.groupby("product_name").agg(
        revenue=("revenue", "sum"),
        profit=("profit", "sum"),
    ).reset_index()
    by_product["margin_pct"] = (by_product["profit"] / by_product["revenue"] * 100).round(2)
    overall_avg_margin = by_product["margin_pct"].mean()

    low_revenue_products = bottom_products(sales_df, n=5)["product_name"].tolist()

    for _, row in by_product.iterrows():
        if row["product_name"] in low_revenue_products and row["margin_pct"] > overall_avg_margin:
            recommendations.append(Recommendation(
                message=(
                    f"'{row['product_name']}' has a strong margin of {row['margin_pct']:.1f}% "
                    f"(above the average of {overall_avg_margin:.1f}%) but low revenue. "
                    f"Recommend increasing commercial promotion for this product."
                ),
                severity="Medium",
                rule="promote_underperforming_high_margin",
            ))

    return recommendations


def rule_pricing_vs_competitors(threshold_pct: float = 15.0) -> list:
    """
    RULE 3: If our average price in a category is more than
    `threshold_pct` percent higher than competitors' average price in
    that category, recommend a pricing/positioning review.
    """
    recommendations = []
    comparison = competitor_price_comparison()

    for _, row in comparison.iterrows():
        if row["price_difference_pct"] > threshold_pct:
            recommendations.append(Recommendation(
                message=(
                    f"In '{row['category']}', our average price (${row['our_avg_price']:.2f}) is "
                    f"{row['price_difference_pct']:.1f}% higher than the competitor average "
                    f"(${row['competitor_avg_price']:.2f}). Recommend reviewing pricing or "
                    f"strengthening the value/feature positioning to justify the premium."
                ),
                severity="Medium",
                rule="pricing_vs_competitors",
            ))

    return recommendations


def rule_portfolio_concentration_risk(sales_df: pd.DataFrame = None, concentration_threshold_pct: float = 20.0) -> list:
    """
    RULE 4: If Class A products (from ABC analysis) make up a small
    percentage of the total product count but drive the vast majority
    of revenue, flag portfolio concentration risk — the business is
    heavily dependent on very few products, which is a business
    continuity risk (e.g. if one supplier issue or quality problem hits
    a Class A product, the impact is disproportionately large).
    """
    recommendations = []
    abc_result = abc_analysis(sales_df)

    total_products = len(abc_result)
    class_a_count = len(abc_result[abc_result["abc_class"] == "A"])

    if total_products == 0:
        return recommendations

    class_a_share_of_products = (class_a_count / total_products) * 100

    if class_a_share_of_products <= concentration_threshold_pct:
        recommendations.append(Recommendation(
            message=(
                f"Only {class_a_count} of {total_products} products "
                f"({class_a_share_of_products:.1f}% of the portfolio) are classified as "
                f"'A' but drive roughly 80% of total revenue. This concentration means the "
                f"business is heavily dependent on a small number of products — consider "
                f"diversifying the portfolio or building contingency plans around these "
                f"key products."
            ),
            severity="Low",
            rule="portfolio_concentration_risk",
        ))

    return recommendations


def generate_all_recommendations() -> list:
    """
    Runs every rule and returns one combined, sorted list of
    recommendations (High severity first), each as a plain dictionary
    ready to display in Streamlit or pass to the AI layer in Phase 9.
    """
    sales_df = get_sales_with_products()

    all_recommendations = []
    all_recommendations += rule_category_margin_review(sales_df)
    all_recommendations += rule_promote_underperforming_high_margin(sales_df)
    all_recommendations += rule_pricing_vs_competitors()
    all_recommendations += rule_portfolio_concentration_risk(sales_df)

    all_recommendations.sort(key=lambda rec: SEVERITY_ORDER[rec.severity])

    return [rec.to_dict() for rec in all_recommendations]