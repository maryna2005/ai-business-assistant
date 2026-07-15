"""
Defines the database schema (tables, primary keys, foreign keys) and
provides functions to create the database, load DataFrames into it,
and run SQL queries against it.
"""

from sqlalchemy import (
    create_engine,
    MetaData,
    Table,
    Column,
    String,
    Float,
    Integer,
    Date,
    ForeignKey,
)
import pandas as pd

DATABASE_PATH = "database/business.db"

# The "engine" is SQLAlchemy's connection to the actual database file.
# sqlite:/// (three slashes) means "a local SQLite file at this path."
engine = create_engine(f"sqlite:///{DATABASE_PATH}")

# MetaData is a container that will hold the definitions of all our tables.
metadata = MetaData()

# --- Table: products (the "master list" of products) ---
products_table = Table(
    "products",
    metadata,
    Column("product_id", String, primary_key=True),
    Column("product_name", String, nullable=False),
    Column("category", String, nullable=False),
    Column("unit_price", Float, nullable=False),
    Column("unit_cost", Float, nullable=False),
    Column("launch_date", Date),
    Column("warranty_years", Integer),
    Column("region", String),
)

# --- Table: customers (the "master list" of customers) ---
customers_table = Table(
    "customers",
    metadata,
    Column("customer_id", String, primary_key=True),
    Column("customer_name", String, nullable=False),
    Column("customer_segment", String),
    Column("country", String),
    Column("join_date", Date),
)

# --- Table: sales (the transaction log — foreign keys point back to
#     products and customers) ---
sales_table = Table(
    "sales",
    metadata,
    Column("sale_id", String, primary_key=True),
    Column("date", Date, nullable=False),
    Column("product_id", String, ForeignKey("products.product_id"), nullable=False),
    Column("customer_id", String, ForeignKey("customers.customer_id"), nullable=False),
    Column("units_sold", Integer, nullable=False),
    Column("discount_percent", Float),
    Column("region", String),
)

# --- Table: competitors (linked by category, not a strict foreign key) ---
competitors_table = Table(
    "competitors",
    metadata,
    Column("competitor_id", String, primary_key=True),
    Column("competitor_name", String),
    Column("competitor_product", String),
    Column("category", String),
    Column("price", Float),
    Column("warranty_years", Integer),
    Column("quality_rating", Float),
)


def create_tables():
    """Creates all four tables in the database file, if they don't
    already exist. Safe to call multiple times — it won't wipe existing
    tables or duplicate them."""
    import os
    os.makedirs("database", exist_ok=True)
    metadata.create_all(engine)


def save_dataframe(df: pd.DataFrame, table_name: str):
    """
    Saves a DataFrame into the given table, REPLACING whatever was there
    before. This is intentional for our use case: every time a user
    uploads a fresh file, we want the table to reflect that new file,
    not append duplicate data on top of old uploads.

    Input:
        df: the cleaned DataFrame to save
        table_name: one of "products", "customers", "sales", "competitors"
    """
    df.to_sql(table_name, engine, if_exists="replace", index=False)


def run_query(sql: str) -> pd.DataFrame:
    """
    Runs a raw SQL query string and returns the result as a DataFrame.
    Wrapped in a try/except so a bad query shows a clear error instead
    of crashing the app.
    """
    try:
        return pd.read_sql(sql, engine)
    except Exception as exc:
        raise RuntimeError(f"Database query failed: {exc}")

if __name__ == "__main__":
    create_tables()
    print(f"Database and tables created at: {DATABASE_PATH}")