import streamlit as st

from src.recommendations import generate_all_recommendations
from src.ai_assistant import generate_executive_summary

st.set_page_config(page_title="Recommendations", layout="wide")

st.title("Recommendations")

# --- Executive Summary section ---
st.subheader("Executive Summary")

if st.button("Generate Executive Summary"):
    with st.spinner("Analyzing business data..."):
        result = generate_executive_summary()

    if result["source"] == "ai":
        st.success("AI-generated summary")
    else:
        st.info(f"Rule-based summary (AI unavailable: {result['error']})")

    st.write(result["summary"])

st.divider()

# --- Rule-based recommendations list ---
st.subheader("Detailed Recommendations")
st.write(
    "These recommendations are generated automatically by a rule-based "
    "engine analyzing your business data."
)

SEVERITY_STYLE = {
    "High": {"icon": "🔴", "display_fn": st.error},
    "Medium": {"icon": "🟠", "display_fn": st.warning},
    "Low": {"icon": "🟢", "display_fn": st.info},
}

try:
    recommendations = generate_all_recommendations()
except Exception as e:
    st.error(
        "Could not generate recommendations. Make sure you've uploaded and "
        "saved products.csv, sales.csv, and competitors.csv on the Upload "
        f"Data page first. (Details: {e})"
    )
    recommendations = []

if recommendations:
    st.write(f"{len(recommendations)} recommendation(s) found")

    severity_filter = st.multiselect(
        "Filter by severity",
        options=["High", "Medium", "Low"],
        default=["High", "Medium", "Low"],
    )

    filtered = [r for r in recommendations if r["severity"] in severity_filter]

    for rec in filtered:
        style = SEVERITY_STYLE[rec["severity"]]
        style["display_fn"](f"{style['icon']} **{rec['severity']}** — {rec['message']}")

    if not filtered:
        st.write("No recommendations match the selected severity filter.")
else:
    st.success(
        "No issues were flagged by the recommendation engine — "
        "the business metrics look healthy based on the current rules."
    )