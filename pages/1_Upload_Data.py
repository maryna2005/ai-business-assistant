import streamlit as st

from src.file_loader import load_uploaded_file, FileLoadError
from src.data_validation import validate_dataset, clean_dataset, REQUIRED_COLUMNS
from src.database import create_tables, save_dataframe

st.set_page_config(page_title="Upload Data", layout="wide")

# Make sure the tables exist every time this page loads — safe to call
# repeatedly, since create_tables() only creates tables that don't exist yet.
create_tables()

st.title("Upload Data")
st.write("Upload a CSV or Excel file to get started.")

dataset_type = st.selectbox(
    "What kind of data is this?",
    options=list(REQUIRED_COLUMNS.keys()),
)

uploaded_file = st.file_uploader(
    "Choose a file",
    type=["csv", "xlsx", "xls"],
)

if uploaded_file is not None:
    try:
        df = load_uploaded_file(uploaded_file)
    except FileLoadError as e:
        st.error(str(e))
    else:
        report = validate_dataset(df, dataset_type)

        if not report.is_valid:
            st.error("This file has problems that must be fixed before it can be used:")
            for issue in report.issues:
                st.write(f"- {issue}")
        else:
            st.success(f"Loaded '{uploaded_file.name}' — {report.row_count} rows.")

            col1, col2, col3, col4 = st.columns(4)
            col1.metric("Data Quality Score", f"{report.quality_score}/100")
            col2.metric("Missing Values", sum(report.missing_value_counts.values()))
            col3.metric("Duplicate Rows", report.duplicate_row_count)
            col4.metric(
                "Invalid Values",
                sum(report.invalid_numeric_counts.values()) + sum(report.invalid_date_counts.values()),
            )

            if report.missing_value_counts:
                st.warning(f"Missing values found in: {report.missing_value_counts}")
            if report.duplicate_row_count > 0:
                st.warning(f"{report.duplicate_row_count} duplicate row(s) will be removed.")
            if report.invalid_numeric_counts:
                st.warning(f"Invalid numeric values (non-numbers or negatives) found in: {report.invalid_numeric_counts}")
            if report.invalid_date_counts:
                st.warning(f"Invalid dates found in: {report.invalid_date_counts}")

            cleaned_df = clean_dataset(df)
            st.write("Preview of cleaned data:")
            st.dataframe(cleaned_df.head(10))

            if st.button("Save to database"):
                save_dataframe(cleaned_df, dataset_type)
                st.success(f"Saved {len(cleaned_df)} rows to the '{dataset_type}' table.")