import streamlit as st
import plotly.express as px

from src.metrics import competitor_price_comparison

st.set_page_config(page_title="Competitor Analysis", layout="wide")

st.title("Competitor Analysis")

try:
    comparison = competitor_price_comparison()
except Exception as e:
    st.error(
        "Could not load data. Make sure you've uploaded and saved "
        f"products.csv and competitors.csv first. (Details: {e})"
    )
    st.stop()

if comparison.empty:
    st.warning("No competitor data found. Please upload competitors.csv first.")
    st.stop()

st.write(
    "Comparing our average price per category against the average "
    "competitor price in the same category. A positive difference means "
    "we are priced higher than competitors."
)

st.subheader("Price Comparison by Category")
fig = px.bar(
    comparison,
    x="category",
    y=["our_avg_price", "competitor_avg_price"],
    barmode="group",
    labels={"value": "Average Price", "variable": "Source"},
)
st.plotly_chart(fig, use_container_width=True)

st.subheader("Price Difference %")
fig_diff = px.bar(
    comparison.sort_values("price_difference_pct"),
    x="category",
    y="price_difference_pct",
    color="price_difference_pct",
    color_continuous_scale=["green", "lightgray", "red"],
    color_continuous_midpoint=0,
    labels={"price_difference_pct": "Price Difference %"},
)
st.plotly_chart(fig_diff, use_container_width=True)

st.subheader("Detailed Comparison")
st.dataframe(comparison, use_container_width=True, hide_index=True)