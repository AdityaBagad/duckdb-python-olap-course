"""
Module 1: Ingestion, Storage, and Schema Verification

Demonstrates creating a persistent DuckDB database file, ingesting heterogeneous
file formats (Hive-partitioned Parquet, CSV, JSONL) using CTAS (Create Table As Select),
and performing automated data quality verification.
"""

from pathlib import Path
import duckdb

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DB_PATH = BASE_DIR / "analytics.duckdb"


def ingest_pipeline(db_path: Path) -> None:
    # Remove existing DB for idempotent execution in this demo
    if db_path.exists():
        db_path.unlink()

    # Context manager guarantees clean WAL (Write-Ahead Log) checkpointing on exit
    with duckdb.connect(str(db_path)) as con:
        # 1. Ingest Hive-partitioned Parquet using globbing and hive_partitioning=True
        parquet_glob = str(DATA_DIR / "events_parquet" / "**" / "*.parquet")
        con.execute(f"""
            CREATE TABLE fact_events AS
            SELECT 
                event_id,
                user_id,
                region,
                category,
                CAST(amount_usd AS DECIMAL(10, 2)) AS amount_usd,
                event_ts
            FROM read_parquet('{parquet_glob}', hive_partitioning = true);
        """)

        # 2. Ingest CSV with automatic type inference (read_csv_auto)
        csv_path = str(DATA_DIR / "users.csv")
        con.execute(f"""
            CREATE TABLE dim_users AS
            SELECT * FROM read_csv_auto('{csv_path}');
        """)

        # 3. Ingest Newline-Delimited JSON
        json_path = str(DATA_DIR / "categories.jsonl")
        con.execute(f"""
            CREATE TABLE dim_categories AS
            SELECT * FROM read_json_auto('{json_path}');
        """)

        # 4. Verify Ingestion & Inspect Catalog Metadata
        print("--- Table Row Counts ---")
        tables = con.execute("""
            SELECT table_name, estimated_size 
            FROM duckdb_tables() 
            WHERE schema_name = 'main';
        """).fetchall()
        for table_name, est_size in tables:
            exact_count = con.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
            print(f"Table: {table_name:<15} | Exact Rows: {exact_count:,} | Est. Size: {est_size:,}")

        print("\n--- Schema Verification (fact_events) ---")
        schema_info = con.execute("DESCRIBE fact_events;").fetchall()
        for col_name, col_type, null, key, default, extra in schema_info:
            print(f"  {col_name:<15} : {col_type} (Nullable: {null})")


if __name__ == "__main__":
    ingest_pipeline(DB_PATH)