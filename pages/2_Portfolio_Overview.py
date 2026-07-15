import streamlit as st
import plotly.express as px

from src.metrics import (
    get_sales_with_products,
    total_revenue,
    gross_profit,
    profit_margin_pct,
    monthly_revenue_trend,
    revenue_contribution_by_category,
    top_products,
)

st.set_page_config(page_title="Portfolio Overview", layout="wide")

st.title("Portfolio Overview")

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

# --- KPI cards ---
col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Revenue", f"${total_revenue(sales_df):,.0f}")
col2.metric("Gross Profit", f"${gross_profit(sales_df):,.0f}")
col3.metric("Profit Margin", f"{profit_margin_pct(sales_df):.1f}%")
col4.metric("Units Sold", f"{int(sales_df['units_sold'].sum()):,}")

st.divider()

# --- Revenue trend chart ---
st.subheader("Revenue Trend")
trend = monthly_revenue_trend(sales_df)
fig_trend = px.line(
    trend,
    x="month",
    y="revenue",
    markers=True,
    labels={"month": "Month", "revenue": "Revenue"},
)
st.plotly_chart(fig_trend, use_container_width=True)

# --- Two columns: category breakdown + top products ---
col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Revenue by Category")
    category_data = revenue_contribution_by_category(sales_df)
    fig_category = px.pie(
        category_data,
        names="category",
        values="revenue",
        hole=0.4,
    )
    st.plotly_chart(fig_category, use_container_width=True)

with col_right:
    st.subheader("Top 5 Products by Revenue")
    top5 = top_products(sales_df, n=5)
    st.dataframe(
        top5[["product_name", "revenue", "contribution_pct"]],
        use_container_width=True,
        hide_index=True,
    )
    st.download_button(
        label="Download as CSV",
        data=top5.to_csv(index=False),
        file_name="top_products.csv",
        mime="text/csv",
    )