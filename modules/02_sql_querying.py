"""
Module 2: Analytical SQL Execution

Demonstrates executing complex analytical queries via DuckDB connection objects,
using parameterized inputs to prevent SQL injection, and utilizing modern SQL
constructs like QUALIFY for window function filtering.
"""

from pathlib import Path
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "analytics.duckdb"


def run_analytical_queries(db_path: Path) -> None:
    # Open in read_only=True mode when only querying existing data
    with duckdb.connect(str(db_path), read_only=True) as con:
        # 1. Parameterized Query: Calculate Gross Margin by Region and Tier
        target_tier = "Enterprise"
        query = """
            SELECT 
                e.region,
                e.category,
                COUNT(e.event_id) AS total_txns,
                ROUND(SUM(e.amount_usd), 2) AS gross_revenue,
                ROUND(SUM(e.amount_usd * c.margin_pct), 2) AS net_margin
            FROM fact_events e
            JOIN dim_users u ON e.user_id = u.user_id
            JOIN dim_categories c ON e.category = c.category
            WHERE u.tier = $1
            GROUP BY ALL
            ORDER BY net_margin DESC
            LIMIT 5;
        """
        print(f"--- Top 5 Revenue Categories ({target_tier} Tier) ---")
        results = con.execute(query, [target_tier]).fetchall()
        for row in results:
            print(row)

        # 2. Window Functions + QUALIFY (eliminates nested CTEs for top-N per group)
        qualify_query = """
            SELECT 
                region,
                user_id,
                SUM(amount_usd) AS total_spend,
                RANK() OVER (PARTITION BY region ORDER BY SUM(amount_usd) DESC) AS region_rank
            FROM fact_events
            GROUP BY region, user_id
            QUALIFY region_rank <= 2
            ORDER BY region, region_rank;
        """
        print("\n--- Top 2 Spenders Per Region (Using QUALIFY) ---")
        for row in con.execute(qualify_query).fetchall():
            print(f"Region: {row[0]:<5} | User: {row[1]} | Spend: ${row[2]:,.2f} | Rank: {row[3]}")


if __name__ == "__main__":
    run_analytical_queries(DB_PATH)