"""
Module 3: DuckDB Relational Python API

Demonstrates object-oriented query construction via method chaining.
Operations on DuckDBPyRelation objects are lazily evaluated and compiled
into a single optimized query plan only when a terminal action (.fetchall(),
.df(), .pl(), .show()) is invoked.
"""

from pathlib import Path
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "analytics.duckdb"


def build_relational_pipeline(db_path: Path) -> None:
    with duckdb.connect(str(db_path), read_only=True) as con:
        # Reference tables as lazy Relation objects (zero data loaded into Python memory yet)
        events = con.table("fact_events")
        users = con.table("dim_users")
        categories = con.table("dim_categories")

        # Compose transformations via method chaining
        high_value_pipeline = (
            events
            .filter("amount_usd > 500.00")
            .join(users, condition="user_id")
            .filter("tier IN ('Pro', 'Enterprise')")
            .join(categories, condition="category")
            .project("""
                region,
                tier,
                category,
                amount_usd,
                ROUND(amount_usd * margin_pct, 2) AS margin_usd
            """)
            .aggregate(
                aggr_expr="region, tier, COUNT(*) AS tx_count, SUM(margin_usd) AS total_margin",
                group_expr="region, tier",
            )
            .order("total_margin DESC")
            .limit(6)
        )

        # Inspect the underlying logical/physical execution plan before execution
        print("--- Physical Execution Plan ---")
        print(high_value_pipeline.explain())

        # Trigger execution and display formatted output
        print("--- Pipeline Output ---")
        high_value_pipeline.show()


if __name__ == "__main__":
    build_relational_pipeline(DB_PATH)