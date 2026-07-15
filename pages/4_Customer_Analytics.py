import streamlit as st
import plotly.express as px

from src.metrics import (
    get_sales_with_customers,
    customer_lifetime_value,
    top_customers,
    revenue_by_segment,
)

st.set_page_config(page_title="Customer Analytics", layout="wide")

st.title("Customer Analytics")

try:
    sales_customers_df = get_sales_with_customers()
except Exception as e:
    st.error(
        "Could not load data. Make sure you've uploaded and saved "
        f"products.csv, sales.csv, and customers.csv first. (Details: {e})"
    )
    st.stop()

if sales_customers_df.empty:
    st.warning("No data found. Please upload data first.")
    st.stop()

clv_table = customer_lifetime_value(sales_customers_df)

# --- KPI cards ---
col1, col2, col3 = st.columns(3)
col1.metric("Total Customers", f"{clv_table['customer_id'].nunique():,}")
col2.metric("Average CLV", f"${clv_table['clv'].mean():,.2f}")
col3.metric("Top Customer CLV", f"${clv_table['clv'].max():,.2f}")

st.divider()

col_left, col_right = st.columns(2)

with col_left:
    st.subheader("Revenue by Customer Segment")
    segment_data = revenue_by_segment(sales_customers_df)
    fig_segment = px.bar(segment_data, x="customer_segment", y="revenue")
    st.plotly_chart(fig_segment, use_container_width=True)

with col_right:
    st.subheader("Top 10 Customers by Lifetime Value")
    top10 = top_customers(sales_customers_df, n=10)
    st.dataframe(
        top10[["customer_name", "customer_segment", "order_count", "avg_order_value", "clv"]],
        use_container_width=True,
        hide_index=True,
    )

st.divider()

st.subheader("All Customers")
segment_filter = st.multiselect(
    "Filter by segment",
    options=sorted(clv_table["customer_segment"].unique()),
    default=sorted(clv_table["customer_segment"].unique()),
)
filtered_clv = clv_table[clv_table["customer_segment"].isin(segment_filter)]
st.dataframe(filtered_clv, use_container_width=True, hide_index=True)