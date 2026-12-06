# DuckDB Engineering Lab

A practical, executable introduction to DuckDB for engineers working with analytical data in Python.

This repository demonstrates how to move from raw CSV, JSONL, and partitioned Parquet files to a persistent analytical database, while introducing the SQL, Python, concurrency, and DataFrame workflows that make DuckDB useful in production-oriented data applications.

> DuckDB is an in-process analytical database: it runs inside your application process rather than as a separate database server. It is optimized for columnar scans, aggregations, joins, and other OLAP workloads.

## Learning Outcomes

After working through the modules, you will understand how to:

- Generate and inspect a small synthetic e-commerce dataset
- Load heterogeneous files into a persistent `.duckdb` database
- Query that database with parameterized SQL
- Build lazy, composable pipelines with the relational Python API
- Explain DuckDB's file locking and multi-process read behavior
- Exchange results with Pandas, Polars, and Apache Arrow
- Inspect execution plans and reason about analytical query performance

## What This Repository Covers

| Module | Concept | Key APIs and features |
| --- | --- | --- |
| [1. Ingestion and storage](modules/01_ingestion_and_storage.py) | Persistent database design and file ingestion | `read_parquet()`, `read_csv_auto()`, `read_json_auto()`, `CREATE TABLE AS`, `DESCRIBE`, `duckdb_tables()` |
| [2. SQL querying](modules/02_sql_querying.py) | Analytical SQL from Python | Parameter binding, aggregations, joins, window functions, `QUALIFY` |
| [3. Relational Python API](modules/03_relational_python_api.py) | Composable lazy query construction | `con.table()`, `filter()`, `join()`, `project()`, `aggregate()`, `explain()`, `show()` |
| [4. Concurrency and locking](modules/04_concurrency_and_locking.py) | Single-writer, multi-reader behavior | Read/write connections, read-only connections, process pools |
| [5. DataFrame interoperability](modules/05_dataframe_interoperability.py) | Pandas, Polars, and DuckDB integration | `.df()`, `.pl()`, replacement scans, Arrow-backed transfers |

## Repository Layout

```text
.
├── data/
│   ├── generate_sample_data.py       # Creates the sample datasets
│   ├── users.csv                     # User dimension
│   ├── categories.jsonl              # Category metadata
│   └── events_parquet/               # Hive-partitioned event fact data
├── modules/
│   ├── 01_ingestion_and_storage.py
│   ├── 02_sql_querying.py
│   ├── 03_relational_python_api.py
│   ├── 04_concurrency_and_locking.py
│   └── 05_dataframe_interoperability.py
├── requirements.txt
└── analytics.duckdb                  # Created or refreshed by Module 1
```

## Prerequisites

- Python 3.12 or later
- A terminal
- Approximately 100 MB of free disk space

The pinned dependency ranges support DuckDB, Pandas, Polars, and Apache Arrow as follows:

```text
duckdb >= 1.1, < 2.0
pandas >= 2.2, < 3.0
polars >= 1.0, < 2.0
pyarrow >= 16.0, < 19.0
```

## Setup

Run all commands from the repository root.

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:PYTHONUTF8 = "1"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

PowerShell may block virtual environment activation if script execution is restricted. Run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` for the current terminal session, or activate with the Command Prompt instead:

```bat
.venv\Scripts\activate.bat
```

## Run the Learning Path

```powershell
# 1. Generate 100,000 synthetic events and dimension tables
python data/generate_sample_data.py

# 2. Build analytics.duckdb and verify the imported schema
python modules/01_ingestion_and_storage.py

# 3. Run analytical SQL
python modules/02_sql_querying.py

# 4. Build and explain a lazy relational pipeline
python modules/03_relational_python_api.py

# 5. Demonstrate locking and concurrent read-only processes
python modules/04_concurrency_and_locking.py

# 6. Export and join Pandas/Polars data
python modules/05_dataframe_interoperability.py
```

Run Module 1 before the other modules. Module 1 creates `analytics.duckdb`; Modules 2–5 open that database as read-only data consumers.

## Data Model

The generated data is intentionally small but representative of a common analytics warehouse shape.

### `fact_events`

The fact table contains 100,000 synthetic events.

| Column | Type | Purpose |
| --- | --- | --- |
| `event_id` | `VARCHAR` | Unique event identifier |
| `user_id` | `INTEGER` | Foreign key to `dim_users` |
| `region` | `VARCHAR` | Geographic partition dimension |
| `category` | `VARCHAR` | Foreign key to `dim_categories` |
| `amount_usd` | `DECIMAL(10,2)` | Transaction amount |
| `event_ts` | `TIMESTAMP` | Event time |

The source Parquet dataset is partitioned by region. DuckDB uses the directory structure and Hive partition metadata to infer the `region` column while reading.

### `dim_users`

The CSV dimension contains approximately 9,000 users with one of three account tiers:

- `Free`
- `Pro`
- `Enterprise`

### `dim_categories`

The JSONL metadata table defines a margin percentage and service-level tier for each product category.

## Engineering Concepts

### In-Process, Not Embedded Pandas

DuckDB executes SQL inside your Python process. It does not require a database server, network hop, or client-server protocol for local workloads. Results can be kept in DuckDB memory and only materialized when application code needs a Python object.

This makes DuckDB a useful boundary for workloads that have outgrown DataFrame-only code but do not yet justify operating a distributed warehouse.

### Lazy Evaluation

In the relational API, operations such as `filter`, `join`, `project`, and `aggregate` compose a query plan. The plan is not fully executed until a terminal operation such as `show()`, `fetchall()`, or `df()` requests results.

Use `explain()` to inspect the generated plan before materializing data. Keeping intermediate transformations inside DuckDB generally avoids unnecessary Python-level loops and object conversion.

### Parameterized SQL

Module 2 binds values with positional parameters such as `$1` instead of interpolating them into SQL strings:

```python
con.execute(
    "SELECT * FROM dim_users WHERE tier = $1",
    ["Enterprise"],
)
```

Prepared parameters separate query structure from data values and reduce SQL injection risk in applications that accept user input.

### Modern Analytical SQL

The examples use features that reduce query nesting and express analytical intent directly:

- `GROUP BY ALL` infers grouping columns from selected non-aggregate expressions.
- `QUALIFY` filters window-function results after window computation.
- Read functions accept glob patterns and can discover partitioned datasets.

Window expressions are evaluated before `QUALIFY`, so an alias such as `region_rank` can be used in the filtering clause.

### Concurrency and Locking

DuckDB's file model allows multiple readers but only one writer for a database file:

- Multiple read-only processes may open the same database concurrently.
- A read/write connection holds the database's write lock.
- Another read/write or read-only connection may conflict while that lock is held.
- Use short-lived write transactions and close connections promptly.

Module 4 demonstrates both the lock conflict and a process pool issuing concurrent read-only scans. It is a behavior demonstration, not a recommendation to implement application coordination solely by retrying failed file opens.

For application-level concurrency, prefer:

1. Separate read-only connections for query workers.
2. One owner for scheduled database writes.
3. Explicit retries for application-level write conflicts.
4. Keeping long-running transactions and result cursors out of write paths.

## DataFrame Interoperability

DuckDB can consume and produce common tabular Python formats:

```python
pdf = con.execute("SELECT * FROM fact_events").df()
pldf = con.execute("SELECT * FROM fact_events").pl()
arrow_table = con.execute("SELECT * FROM fact_events").arrow()
```

The `.df()` and `.pl()` methods register Pandas or Polars as data sources and materialize query results in the requested format. Arrow-backed conversion reduces copying for supported DataFrame and dtype combinations; it is not a guarantee that every conversion is zero-copy.

DuckDB can also query local Pandas or Polars variables referenced in a SQL `FROM` clause. This replacement-scan behavior is useful for joining a database table to an in-memory DataFrame or validating a locally transformed dataset.

## Performance Checklist

Use these checks while extending the examples:

1. **Measure first:** use `EXPLAIN ANALYZE` for queries where actual row counts and operator timing matter.
2. **Read only required columns:** avoid `SELECT *` in large analytical pipelines.
3. **Prefer Parquet for columnar data:** it supports type preservation, compression, and partition pruning.
4. **Use partitioning deliberately:** partition facts by dimensions that dominate file filters, such as date or region.
5. **Keep data types explicit:** validate or cast source types when building stable tables.
6. **Create only needed indexes:** DuckDB does not require indexes for many analytical scans, and broad indexing is not free.
7. **Avoid unnecessary materialization:** let DuckDB pipeline a relation from source to final aggregation.
8. **Test concurrency in process:** threads and OS processes have different locking and scheduling behavior.

## Troubleshooting

### Database is locked

Close the write connection or process that is holding `analytics.duckdb`, then rerun the read-only module. Module 4 intentionally opens a writer and catches the lock conflict.

### Module 1 reports stale or missing data

From the repository root, regenerate the source files and rebuild the database:

```powershell
python data/generate_sample_data.py
python modules/01_ingestion_and_storage.py
```

Module 1 deletes and recreates `analytics.duckdb` so it is safe to rerun for this demo.

### Multiprocess example does not work on Windows

Run the script directly from a terminal:

```powershell
python modules/04_concurrency_and_locking.py
```

The process pool worker must be protected by an `if __name__ == "__main__"` entry point, which is already included in the module.

### Virtual environment activation is unavailable

Use the environment's Python executable directly:

- Windows: `.venv\Scripts\python.exe`
- macOS/Linux: `.venv/bin/python`

For example:

```powershell
.venv\Scripts\python.exe data/generate_sample_data.py
```

## Next Steps

After completing the repository, useful extensions include:

- Replacing Python-generated data with a real ingestion source
- Adding data-quality assertions around nulls, uniqueness, and referential integrity
- Benchmarking filter pushdown on partitioned Parquet
- Comparing `EXPLAIN` plans for join order and projection pushdown
- Persisting incremental loads with idempotent staging tables
- Exporting aggregated results to Parquet or Arrow IPC
- Wrapping the examples in a CLI or scheduled data pipeline
