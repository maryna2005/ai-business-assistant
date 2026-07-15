"""
Business metric calculations. Every function here takes already-loaded
data (via SQL queries against our database) and returns a calculated
Python number or a small summary DataFrame. No UI code and no AI code
belongs in this file — that separation is what lets these functions be
tested independently and reused across multiple dashboard pages.
"""

import pandas as pd

from src.database import run_query


# ============================================================
# Lesson 6A — base data, revenue, cost, profit, margin, ASP
# ============================================================

def get_sales_with_products() -> pd.DataFrame:
    """
    Returns one row per sale, joined with its product's price and cost.
    This is the base dataset almost every metric in this file builds on,
    so we compute it once here rather than repeating the same JOIN in
    every single function below.
    """
    query = """
    SELECT
        sales.sale_id,
        sales.date,
        sales.customer_id,
        sales.units_sold,
        sales.discount_percent,
        sales.region,
        products.product_id,
        products.product_name,
        products.category,
        products.unit_price,
        products.unit_cost
    FROM sales
    JOIN products ON sales.product_id = products.product_id;
    """
    df = run_query(query)
    df["date"] = pd.to_datetime(df["date"])

    discount_multiplier = 1 - (df["discount_percent"].fillna(0) / 100)
    df["actual_unit_price"] = df["unit_price"] * discount_multiplier

    df["revenue"] = df["units_sold"] * df["actual_unit_price"]
    df["cost"] = df["units_sold"] * df["unit_cost"]
    df["profit"] = df["revenue"] - df["cost"]

    return df


def total_revenue(sales_df: pd.DataFrame = None) -> float:
    """
    Formula: SUM(units_sold x actual selling price after discount)
    Business meaning: the total money brought in from all sales, before
    subtracting any costs. This is the "top line" every business review
    starts with.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()
    return round(float(sales_df["revenue"].sum()), 2)


def total_cost(sales_df: pd.DataFrame = None) -> float:
    """
    Formula: SUM(units_sold x unit_cost)
    Business meaning: how much it cost the company to produce/acquire
    everything that was sold. This is "Cost of Goods Sold" (COGS).
    """
    if sales_df is None:
        sales_df = get_sales_with_products()
    return round(float(sales_df["cost"].sum()), 2)


def gross_profit(sales_df: pd.DataFrame = None) -> float:
    """
    Formula: Total Revenue - Total Cost
    Business meaning: what's actually left after paying for the goods
    themselves (before other expenses like marketing, salaries, rent).
    """
    if sales_df is None:
        sales_df = get_sales_with_products()
    return round(total_revenue(sales_df) - total_cost(sales_df), 2)


def profit_margin_pct(sales_df: pd.DataFrame = None) -> float:
    """
    Formula: (Gross Profit / Total Revenue) x 100
    Business meaning: what percentage of each dollar/euro of revenue is
    actually profit.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()
    revenue = total_revenue(sales_df)
    if revenue == 0:
        return 0.0
    profit = gross_profit(sales_df)
    return round((profit / revenue) * 100, 2)


def average_selling_price(sales_df: pd.DataFrame = None) -> float:
    """
    Formula: Total Revenue / Total Units Sold
    Business meaning: on average, how much money comes in per unit sold,
    accounting for discounts.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()
    total_units = sales_df["units_sold"].sum()
    if total_units == 0:
        return 0.0
    return round(total_revenue(sales_df) / total_units, 2)


# ============================================================
# Lesson 6B — growth, contribution, top/bottom products
# ============================================================

def monthly_revenue_trend(sales_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula: SUM(revenue) grouped by year-month
    Business meaning: shows whether the business is growing, flat, or
    shrinking over time, and reveals seasonal patterns.
    Output: DataFrame with columns ["month", "revenue"], sorted oldest to newest.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()

    monthly = sales_df.copy()
    monthly["month"] = monthly["date"].dt.to_period("M").astype(str)
    result = monthly.groupby("month")["revenue"].sum().reset_index()
    result = result.sort_values("month")
    result["revenue"] = result["revenue"].round(2)
    return result


def month_over_month_growth(sales_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula: ((This Month's Revenue - Last Month's Revenue) / Last Month's Revenue) x 100
    Business meaning: the percentage change in revenue from one month to
    the next.
    Output: DataFrame with columns ["month", "revenue", "growth_pct"].
    """
    trend = monthly_revenue_trend(sales_df)
    trend["growth_pct"] = trend["revenue"].pct_change() * 100
    trend["growth_pct"] = trend["growth_pct"].round(2)
    return trend


def revenue_contribution_by_product(sales_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula: (Product Revenue / Total Revenue) x 100
    Business meaning: what percentage of total revenue each product is
    responsible for.
    Output: DataFrame with columns ["product_name", "revenue", "contribution_pct"],
    sorted highest contribution first.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()

    by_product = sales_df.groupby("product_name")["revenue"].sum().reset_index()
    total = by_product["revenue"].sum()
    by_product["contribution_pct"] = (by_product["revenue"] / total * 100).round(2)
    by_product["revenue"] = by_product["revenue"].round(2)
    return by_product.sort_values("contribution_pct", ascending=False).reset_index(drop=True)


def revenue_contribution_by_category(sales_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Same formula and meaning as revenue_contribution_by_product, but
    grouped by category instead of individual product.
    """
    if sales_df is None:
        sales_df = get_sales_with_products()

    by_category = sales_df.groupby("category")["revenue"].sum().reset_index()
    total = by_category["revenue"].sum()
    by_category["contribution_pct"] = (by_category["revenue"] / total * 100).round(2)
    by_category["revenue"] = by_category["revenue"].round(2)
    return by_category.sort_values("contribution_pct", ascending=False).reset_index(drop=True)


def top_products(sales_df: pd.DataFrame = None, n: int = 5) -> pd.DataFrame:
    """
    Returns the top N products by revenue.
    Business meaning: the "hero" products a business relies on most.
    """
    contribution = revenue_contribution_by_product(sales_df)
    return contribution.head(n)


def bottom_products(sales_df: pd.DataFrame = None, n: int = 5) -> pd.DataFrame:
    """
    Returns the bottom N products by revenue (excluding zero-revenue
    products).
    Business meaning: candidates for closer review — possibly pricing
    issues, poor positioning, or discontinuation candidates.
    """
    contribution = revenue_contribution_by_product(sales_df)
    nonzero = contribution[contribution["revenue"] > 0]
    return nonzero.tail(n).sort_values("contribution_pct")


# ============================================================
# Lesson 6C — customers (CLV) and regional performance
# ============================================================

def get_sales_with_customers() -> pd.DataFrame:
    """
    Returns one row per sale, joined with product info (via
    get_sales_with_products) AND customer info. This is the base
    dataset for anything customer-related.
    """
    sales_products = get_sales_with_products()

    customers_query = """
    SELECT customer_id, customer_name, customer_segment, country, join_date
    FROM customers;
    """
    customers_df = run_query(customers_query)

    merged = sales_products.merge(customers_df, on="customer_id", how="left")
    return merged


def customer_lifetime_value(sales_customers_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula (simplified CLV): Average Order Value x Purchase Frequency
    (which simplifies to: total revenue from that customer over the
    period of data we have).

    Business meaning: estimates how much total value a customer brings,
    so the company knows how much is reasonable to spend acquiring or
    retaining customers like them.

    Output: DataFrame with columns
    ["customer_id", "customer_name", "customer_segment", "order_count",
     "avg_order_value", "clv"], sorted by clv descending.
    """
    if sales_customers_df is None:
        sales_customers_df = get_sales_with_customers()

    grouped = sales_customers_df.groupby(
        ["customer_id", "customer_name", "customer_segment"]
    ).agg(
        order_count=("sale_id", "count"),
        total_revenue=("revenue", "sum"),
    ).reset_index()

    grouped["avg_order_value"] = (grouped["total_revenue"] / grouped["order_count"]).round(2)
    grouped["clv"] = grouped["total_revenue"].round(2)
    grouped = grouped.drop(columns=["total_revenue"])

    return grouped.sort_values("clv", ascending=False).reset_index(drop=True)


def top_customers(sales_customers_df: pd.DataFrame = None, n: int = 10) -> pd.DataFrame:
    """Returns the top N customers by CLV. Business meaning: the
    accounts most worth protecting and investing relationship time in."""
    clv_table = customer_lifetime_value(sales_customers_df)
    return clv_table.head(n)


def revenue_by_segment(sales_customers_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula: SUM(revenue) grouped by customer_segment
    Business meaning: shows which type of customer (e.g. Enterprise vs
    SMB vs Consumer) actually drives the business.
    """
    if sales_customers_df is None:
        sales_customers_df = get_sales_with_customers()

    result = sales_customers_df.groupby("customer_segment")["revenue"].sum().reset_index()
    result["revenue"] = result["revenue"].round(2)
    return result.sort_values("revenue", ascending=False).reset_index(drop=True)


def regional_performance(sales_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula: SUM(revenue), SUM(profit), and margin % grouped by region
    Business meaning: reveals which geographic regions are strong,
    which are underperforming, and where margin is being squeezed even
    if revenue looks fine.
    Output: DataFrame with columns ["region", "revenue", "profit", "margin_pct"].
    """
    if sales_df is None:
        sales_df = get_sales_with_products()

    grouped = sales_df.groupby("region").agg(
        revenue=("revenue", "sum"),
        profit=("profit", "sum"),
    ).reset_index()

    grouped["margin_pct"] = (grouped["profit"] / grouped["revenue"] * 100).round(2)
    grouped["revenue"] = grouped["revenue"].round(2)
    grouped["profit"] = grouped["profit"].round(2)

    return grouped.sort_values("revenue", ascending=False).reset_index(drop=True)


# ============================================================
# Lesson 6D — ABC analysis and competitor price comparison
# ============================================================

def abc_analysis(sales_df: pd.DataFrame = None) -> pd.DataFrame:
    """
    Formula: rank products by revenue (highest first), calculate the
    running (cumulative) percentage of total revenue as you move down
    the list, then classify:
        - Class A: products up to the point where cumulative revenue reaches 80%
        - Class B: products from 80% up to 95% cumulative revenue
        - Class C: the remaining products (last 5% of cumulative revenue)

    Business meaning: the classic "80/20 rule" applied to a product
    portfolio. Class A products are the vital few driving most of the
    business — they deserve the most attention. Class C products
    contribute very little individually.

    Output: DataFrame with columns
    ["product_name", "revenue", "contribution_pct", "cumulative_pct", "abc_class"],
    sorted by revenue descending.
    """
    contribution = revenue_contribution_by_product(sales_df)
    contribution = contribution.sort_values("revenue", ascending=False).reset_index(drop=True)

    contribution["cumulative_pct"] = contribution["contribution_pct"].cumsum().round(2)

    def classify(cumulative_pct):
        if cumulative_pct <= 80:
            return "A"
        elif cumulative_pct <= 95:
            return "B"
        else:
            return "C"

    contribution["abc_class"] = contribution["cumulative_pct"].apply(classify)
    return contribution


def competitor_price_comparison() -> pd.DataFrame:
    """
    Formula: for each category, compare our average unit_price against
    the average competitor price in that same category.
        price_difference_pct = ((our_avg_price - competitor_avg_price) / competitor_avg_price) x 100

    Business meaning: a positive percentage means we're priced ABOVE
    competitors in that category; a negative percentage means we're
    priced BELOW competitors.

    Output: DataFrame with columns
    ["category", "our_avg_price", "competitor_avg_price", "price_difference_pct"].
    """
    our_prices_query = """
    SELECT category, AVG(unit_price) AS our_avg_price
    FROM products
    GROUP BY category;
    """
    our_prices = run_query(our_prices_query)

    competitor_prices_query = """
    SELECT category, AVG(price) AS competitor_avg_price
    FROM competitors
    GROUP BY category;
    """
    competitor_prices = run_query(competitor_prices_query)

    comparison = our_prices.merge(competitor_prices, on="category", how="inner")
    comparison["our_avg_price"] = comparison["our_avg_price"].round(2)
    comparison["competitor_avg_price"] = comparison["competitor_avg_price"].round(2)
    comparison["price_difference_pct"] = (
        (comparison["our_avg_price"] - comparison["competitor_avg_price"])
        / comparison["competitor_avg_price"] * 100
    ).round(2)

    return comparison.sort_values("price_difference_pct", ascending=False).reset_index(drop=True)