"""
Tests for src/data_validation.py. Run with:
    python -m unittest tests/test_data_validation.py
"""

import unittest
import pandas as pd

from src.data_validation import validate_dataset, clean_dataset


class TestDataValidation(unittest.TestCase):

    def test_valid_products_dataframe_passes(self):
        """A clean, correctly-shaped products DataFrame should validate
        with no issues and a perfect quality score."""
        df = pd.DataFrame({
            "product_id": ["PRD-0001", "PRD-0002"],
            "product_name": ["Desk Lamp", "Kettle"],
            "category": ["Lighting", "Kitchen Appliances"],
            "unit_price": [25.0, 40.0],
            "unit_cost": [10.0, 15.0],
        })

        report = validate_dataset(df, "products")

        self.assertTrue(report.is_valid)
        self.assertEqual(report.quality_score, 100)
        self.assertEqual(report.duplicate_row_count, 0)

    def test_missing_required_column_fails(self):
        """A products DataFrame missing 'unit_cost' should fail
        validation with a clear issue message."""
        df = pd.DataFrame({
            "product_id": ["PRD-0001"],
            "product_name": ["Desk Lamp"],
            "category": ["Lighting"],
            "unit_price": [25.0],
            # unit_cost is intentionally missing
        })

        report = validate_dataset(df, "products")

        self.assertFalse(report.is_valid)
        self.assertTrue(any("unit_cost" in issue for issue in report.issues))

    def test_negative_price_is_flagged(self):
        """A negative unit_price should be caught by numeric validation,
        even though all required columns are present."""
        df = pd.DataFrame({
            "product_id": ["PRD-0001"],
            "product_name": ["Desk Lamp"],
            "category": ["Lighting"],
            "unit_price": [-25.0],
            "unit_cost": [10.0],
        })

        report = validate_dataset(df, "products")

        self.assertTrue(report.is_valid)  # still valid shape, just flagged
        self.assertIn("unit_price", report.invalid_numeric_counts)

    def test_duplicate_rows_are_counted(self):
        """Two identical rows should be detected as one duplicate."""
        df = pd.DataFrame({
            "product_id": ["PRD-0001", "PRD-0001"],
            "product_name": ["Desk Lamp", "Desk Lamp"],
            "category": ["Lighting", "Lighting"],
            "unit_price": [25.0, 25.0],
            "unit_cost": [10.0, 10.0],
        })

        report = validate_dataset(df, "products")

        self.assertEqual(report.duplicate_row_count, 1)

    def test_clean_dataset_removes_duplicates(self):
        """clean_dataset should reduce a 2-row DataFrame with one
        duplicate down to 1 unique row."""
        df = pd.DataFrame({
            "product_id": ["PRD-0001", "PRD-0001"],
            "product_name": ["Desk Lamp", "Desk Lamp"],
        })

        cleaned = clean_dataset(df)

        self.assertEqual(len(cleaned), 1)


if __name__ == "__main__":
    unittest.main()