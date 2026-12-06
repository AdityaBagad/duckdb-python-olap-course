"""
Module 4: Concurrency and Locking Architecture

DuckDB enforces strict ACID compliance via optimistic concurrency control (OCC)
with a Single-Writer, Multiple-Reader (SWMR) file-locking model:
  1. Within a single Python process: Multiple threads can read/write concurrently
     using separate cursors created via `con.cursor()`.
  2. Across OS processes:
     - Multiple processes CAN open the same database simultaneously IF ALL of them
       specify `read_only=True`.
     - If one process holds a read/write lock, NO other process can open the file
       (even in `read_only=True` mode) until the writer closes its connection.
"""

from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import duckdb

DB_PATH = Path(__file__).resolve().parent.parent / "analytics.duckdb"


def worker_read_task(region: str, db_path: str) -> tuple[str, float]:
    """Executed in a separate OS process; must open with read_only=True."""
    with duckdb.connect(db_path, read_only=True) as con:
        res = con.execute(
            "SELECT SUM(amount_usd) FROM fact_events WHERE region = $1",
            [region],
        ).fetchone()[0]
        return region, float(res)


def demonstrate_concurrency(db_path: Path) -> None:
    # 1. Demonstrate Lock Conflict when a Writer holds the file lock
    print("--- 1. Demonstrating OS File Lock Conflict ---")
    writer_con = duckdb.connect(str(db_path), read_only=False)
    try:
        # Attempting a second connection from the same/another process while writer is active
        duckdb.connect(str(db_path), read_only=True)
    except (duckdb.IOException, duckdb.ConnectionException) as exc:
        print(f"Expected Lock Error Caught:\n  {exc}\n")
    finally:
        # Always release the write lock before spawning read-only workers
        writer_con.close()

    # 2. Demonstrate Multi-Process Concurrent Reads (read_only=True)
    print("--- 2. Executing Concurrent Multi-Process Reads ---")
    regions = ["NA", "EU", "APAC", "LATAM"]
    with ProcessPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(worker_read_task, r, str(db_path)) for r in regions]
        for future in futures:
            region, total = future.result()
            print(f"Worker result -> Region: {region:<5} | Total Revenue: ${total:,.2f}")


if __name__ == "__main__":
    demonstrate_concurrency(DB_PATH)