"""
Tests for src/metrics.py. Run with:
    python -m unittest tests/test_metrics.py

These tests build small, handmade DataFrames with known values instead
of reading from the real database, so results are always predictable
and don't depend on whatever data happens to be uploaded.
"""

import unittest
import pandas as pd

from src.metrics import (
    total_revenue,
    total_cost,
    gross_profit,
    profit_margin_pct,
    average_selling_price,
)


def make_sample_sales_df():
    """
    Builds a small DataFrame shaped exactly like what
    get_sales_with_products() would return, with 2 sales whose
    revenue/cost/profit we've calculated by hand:

    Sale 1: 3 units, $10 price, $4 cost, 0% discount
        -> revenue $30, cost $12, profit $18
    Sale 2: 2 units, $20 price, $8 cost, 10% discount
        -> actual price $18, revenue $36, cost $16, profit $20

    Totals: revenue $66, cost $28, profit $38, margin ~57.58%
    """
    df = pd.DataFrame({
        "units_sold": [3, 2],
        "unit_price": [10.0, 20.0],
        "unit_cost": [4.0, 8.0],
        "discount_percent": [0, 10],
    })
    discount_multiplier = 1 - (df["discount_percent"] / 100)
    df["actual_unit_price"] = df["unit_price"] * discount_multiplier
    df["revenue"] = df["units_sold"] * df["actual_unit_price"]
    df["cost"] = df["units_sold"] * df["unit_cost"]
    df["profit"] = df["revenue"] - df["cost"]
    return df


class TestMetrics(unittest.TestCase):

    def setUp(self):
        """
        Runs automatically before EVERY test method in this class.
        Building the sample DataFrame once here (instead of repeating
        it in every test) keeps each test method focused on just the
        assertion it's checking.
        """
        self.sales_df = make_sample_sales_df()

    def test_total_revenue(self):
        self.assertEqual(total_revenue(self.sales_df), 66.0)

    def test_total_cost(self):
        self.assertEqual(total_cost(self.sales_df), 28.0)

    def test_gross_profit(self):
        self.assertEqual(gross_profit(self.sales_df), 38.0)

    def test_profit_margin_pct(self):
        # Using assertAlmostEqual instead of assertEqual for this one:
        # 38/66*100 is a repeating decimal, so rounding differences of a
        # tiny fraction are expected and fine. places=2 means "must
        # match to within 2 decimal places."
        self.assertAlmostEqual(profit_margin_pct(self.sales_df), 57.58, places=2)

    def test_average_selling_price(self):
        # Total revenue $66 / total units 5 = $13.20
        self.assertEqual(average_selling_price(self.sales_df), 13.2)

    def test_profit_margin_with_zero_revenue(self):
        """Edge case: an empty sales DataFrame should return 0%
        margin, not crash with a division-by-zero error."""
        empty_df = pd.DataFrame({
            "units_sold": [], "unit_price": [], "unit_cost": [],
            "discount_percent": [], "actual_unit_price": [],
            "revenue": [], "cost": [], "profit": [],
        })
        self.assertEqual(profit_margin_pct(empty_df), 0.0)


if __name__ == "__main__":
    unittest.main()