import streamlit as st
import pandas as pd

from src.data_validation import clean_dataset
from src.database import create_tables, save_dataframe

st.set_page_config(page_title="AI Business Assistant", layout="wide")

create_tables()

st.title("AI Business Assistant")
st.write(
    "An AI-powered business analytics platform. Upload your business data, "
    "and this app will clean it, calculate KPIs, show interactive dashboards, "
    "and generate business recommendations."
)

st.info("Use the sidebar to navigate between pages: Upload Data, Portfolio Overview, Sales Analytics, and more.")

st.divider()

st.subheader("New here? Try it instantly with sample data")
st.write(
    "Click below to load a realistic sample dataset (a home appliances and "
    "lighting company) so you can explore every page without uploading your own files."
)

if st.button("Load Sample Data"):
    sample_files = {
        "products": "data/sample/products.csv",
        "customers": "data/sample/customers.csv",
        "sales": "data/sample/sales.csv",
        "competitors": "data/sample/competitors.csv",
    }

    progress = st.progress(0, text="Loading sample data...")
    for i, (dataset_type, path) in enumerate(sample_files.items()):
        raw_df = pd.read_csv(path)
        cleaned_df = clean_dataset(raw_df)
        save_dataframe(cleaned_df, dataset_type)
        progress.progress((i + 1) / len(sample_files), text=f"Loaded {dataset_type}...")

    progress.empty()
    st.success("Sample data loaded! Explore the pages in the sidebar.")