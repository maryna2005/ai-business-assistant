import streamlit as st
import plotly.express as px

from src.metrics import (
    get_sales_with_products,
    total_revenue,
    average_selling_price,
    monthly_revenue_trend,
    month_over_month_growth,
)

st.set_page_config(page_title="Sales Analytics", layout="wide")

st.title("Sales Analytics")

try:
    sales_df = get_sales_with_products()
except Exception as e:
    st.error(
        "Could not load data. Make sure you've uploaded and saved "
        f"products.csv and sales.csv on the Upload Data page first. (Details: {e})"
    )
    st.stop()

if sales_df.empty:
    st.warning("No sales data found. Please upload data first.")
    st.stop()

# --- Filters (sidebar) ---
st.sidebar.header("Filters")

min_date = sales_df["date"].min().date()
max_date = sales_df["date"].max().date()

date_range = st.sidebar.date_input(
    "Date range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

regions = st.sidebar.multiselect(
    "Region",
    options=sorted(sales_df["region"].unique()),
    default=sorted(sales_df["region"].unique()),
)

categories = st.sidebar.multiselect(
    "Category",
    options=sorted(sales_df["category"].unique()),
    default=sorted(sales_df["category"].unique()),
)

# --- Apply filters ---
# date_input returns a single date if the user hasn't picked a full range
# yet — this check avoids crashing while they're still selecting.
if len(date_range) == 2:
    start_date, end_date = date_range
    filtered_df = sales_df[
        (sales_df["date"].dt.date >= start_date)
        & (sales_df["date"].dt.date <= end_date)
        & (sales_df["region"].isin(regions))
        & (sales_df["category"].isin(categories))
    ]
else:
    filtered_df = sales_df[
        (sales_df["region"].isin(regions))
        & (sales_df["category"].isin(categories))
    ]

if filtered_df.empty:
    st.warning("No data matches the selected filters. Try widening your selection.")
    st.stop()

# --- KPI cards (reflect the FILTERED data) ---
col1, col2, col3 = st.columns(3)
col1.metric("Revenue", f"${total_revenue(filtered_df):,.0f}")
col2.metric("Units Sold", f"{int(filtered_df['units_sold'].sum()):,}")
col3.metric("Average Selling Price", f"${average_selling_price(filtered_df):,.2f}")

st.divider()

# --- Revenue trend with forecast-style dotted continuation ---
st.subheader("Revenue Trend")
trend = monthly_revenue_trend(filtered_df)
fig_trend = px.line(trend, x="month", y="revenue", markers=True)
st.plotly_chart(fig_trend, use_container_width=True)

# --- Growth chart ---
st.subheader("Month-over-Month Growth")
growth = month_over_month_growth(filtered_df)
fig_growth = px.bar(
    growth.dropna(subset=["growth_pct"]),
    x="month",
    y="growth_pct",
    color="growth_pct",
    color_continuous_scale=["red", "lightgray", "green"],
    color_continuous_midpoint=0,
    labels={"growth_pct": "Growth %"},
)
st.plotly_chart(fig_growth, use_container_width=True)

# --- Revenue by category, filtered ---
st.subheader("Revenue by Category (filtered)")
by_category = filtered_df.groupby("category")["revenue"].sum().reset_index()
fig_bar = px.bar(by_category.sort_values("revenue", ascending=False), x="category", y="revenue")
st.plotly_chart(fig_bar, use_container_width=True)