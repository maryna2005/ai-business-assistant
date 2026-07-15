"""
Validates DataFrames against an expected schema for each dataset type
(products, customers, sales, competitors). Returns a structured report
instead of raising exceptions immediately, so the UI can show ALL
problems at once rather than stopping at the first one.
"""

import pandas as pd

# Every dataset type we accept, and which columns MUST be present.
REQUIRED_COLUMNS = {
    "products": ["product_id", "product_name", "category", "unit_price", "unit_cost"],
    "customers": ["customer_id", "customer_name", "customer_segment", "country"],
    "sales": ["sale_id", "date", "product_id", "customer_id", "units_sold"],
    "competitors": ["competitor_id", "category", "price"],
}

# Columns that must contain numbers >= 0 (prices, costs, quantities).
# Negative values here almost always indicate a data-entry mistake.
NON_NEGATIVE_NUMERIC_COLUMNS = {
    "products": ["unit_price", "unit_cost"],
    "customers": [],
    "sales": ["units_sold"],
    "competitors": ["price"],
}

# Columns that must contain valid, parseable dates.
DATE_COLUMNS = {
    "products": [],
    "customers": ["join_date"] if False else [],  # placeholder pattern explained below
    "sales": ["date"],
    "competitors": [],
}


class ValidationReport:
    """Holds the results of validating one DataFrame: a quality score,
    a list of problems found, and whether the data is usable at all."""

    def __init__(self):
        self.issues: list[str] = []
        self.missing_value_counts: dict[str, int] = {}
        self.duplicate_row_count: int = 0
        self.invalid_numeric_counts: dict[str, int] = {}
        self.invalid_date_counts: dict[str, int] = {}
        self.row_count: int = 0

    def add_issue(self, message: str):
        self.issues.append(message)

    @property
    def is_valid(self) -> bool:
        return len(self.issues) == 0

    @property
    def quality_score(self) -> int:
        if self.row_count == 0:
            return 0
        score = 100
        total_missing = sum(self.missing_value_counts.values())
        total_invalid_numeric = sum(self.invalid_numeric_counts.values())
        total_invalid_dates = sum(self.invalid_date_counts.values())

        missing_penalty = min(30, (total_missing / self.row_count) * 100)
        duplicate_penalty = min(20, (self.duplicate_row_count / self.row_count) * 100)
        numeric_penalty = min(30, (total_invalid_numeric / self.row_count) * 100)
        date_penalty = min(20, (total_invalid_dates / self.row_count) * 100)

        score -= missing_penalty + duplicate_penalty + numeric_penalty + date_penalty
        return max(0, round(score))


def validate_dataset(df: pd.DataFrame, dataset_type: str) -> ValidationReport:
    """
    Checks a DataFrame against the expected schema for the given dataset_type:
    required columns, missing values, duplicate rows, invalid numeric values
    (negative prices/quantities), and invalid dates.
    """
    report = ValidationReport()
    report.row_count = len(df)

    if dataset_type not in REQUIRED_COLUMNS:
        report.add_issue(f"Unknown dataset type: '{dataset_type}'.")
        return report

    expected_columns = REQUIRED_COLUMNS[dataset_type]
    missing_columns = [col for col in expected_columns if col not in df.columns]

    if missing_columns:
        report.add_issue(
            f"Missing required column(s): {', '.join(missing_columns)}. "
            f"Expected columns for '{dataset_type}' are: {', '.join(expected_columns)}."
        )
        return report

    # --- Missing values ---
    for col in expected_columns:
        missing_count = int(df[col].isna().sum())
        if missing_count > 0:
            report.missing_value_counts[col] = missing_count

    # --- Duplicate rows ---
    report.duplicate_row_count = int(df.duplicated().sum())

    # --- Numeric validation: must be a number AND not negative ---
    for col in NON_NEGATIVE_NUMERIC_COLUMNS.get(dataset_type, []):
        if col not in df.columns:
            continue
        numeric_col = pd.to_numeric(df[col], errors="coerce")
        # A value is invalid if it couldn't be converted to a number at all
        # (became NaN even though the original wasn't NaN) OR if it's negative.
        not_a_number = numeric_col.isna() & df[col].notna()
        negative = numeric_col < 0
        invalid_count = int((not_a_number | negative).sum())
        if invalid_count > 0:
            report.invalid_numeric_counts[col] = invalid_count

    # --- Date validation: must be a parseable date ---
    for col in DATE_COLUMNS.get(dataset_type, []):
        if col not in df.columns:
            continue
        parsed_dates = pd.to_datetime(df[col], errors="coerce")
        invalid_dates = int((parsed_dates.isna() & df[col].notna()).sum())
        if invalid_dates > 0:
            report.invalid_date_counts[col] = invalid_dates

    return report


def clean_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """
    Applies safe, non-destructive cleaning: removes exact duplicate rows
    and resets the index. Missing/invalid VALUES are deliberately left
    as-is here — those decisions belong to each metric calculation later.
    """
    cleaned = df.drop_duplicates().reset_index(drop=True)
    return cleaned