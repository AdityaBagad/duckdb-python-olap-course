"""
Module 5: Pandas, Polars, and Apache Arrow Interoperability

Demonstrates:
  1. Exporting query results directly into Pandas (.df()) and Polars (.pl()).
  2. Querying in-memory Pandas and Polars DataFrames directly using SQL via
     DuckDB's "replacement scan" engine (zero-copy via Apache Arrow C Data Interface).
"""

from pathlib import Path
import duckdb
import pandas as pd
import polars as pl

DB_PATH = Path(__file__).resolve().parent.parent / "analytics.duckdb"


def dataframe_interoperability(db_path: Path) -> None:
    with duckdb.connect(str(db_path), read_only=True) as con:
        base_query = """
            SELECT 
                region,
                category,
                COUNT(*) AS event_count,
                SUM(amount_usd) AS total_amount
            FROM fact_events
            GROUP BY region, category
        """

        # 1. Materialize directly as a Pandas DataFrame
        pdf: pd.DataFrame = con.execute(base_query).df()
        print(f"--- Pandas DataFrame ({type(pdf)}) ---")
        print(pdf.head(3), "\n")

        # 2. Materialize directly as a Polars DataFrame (Zero-copy Arrow transfer)
        pl_df: pl.DataFrame = con.execute(base_query).pl()
        print(f"--- Polars DataFrame ({type(pl_df)}) ---")
        print(pl_df.head(3), "\n")

        # 3. Replacement Scans: Query local Python DataFrames directly via SQL
        # DuckDB automatically detects local variables referenced in the FROM clause
        polars_enriched = pl_df.with_columns(
            (pl.col("total_amount") / pl.col("event_count")).alias("avg_ticket_size")
        )

        # Join an in-memory Polars DataFrame with an in-memory Pandas DataFrame in DuckDB
        cross_engine_df = con.execute("""
            SELECT 
                p.region,
                p.category,
                ROUND(p.avg_ticket_size, 2) AS avg_ticket_usd
            FROM polars_enriched p
            WHERE p.avg_ticket_size > 1250.0
            ORDER BY avg_ticket_usd DESC
        """).pl()

        print("--- Cross-Engine SQL Query on In-Memory Polars DataFrame ---")
        print(cross_engine_df)


if __name__ == "__main__":
    dataframe_interoperability(DB_PATH)