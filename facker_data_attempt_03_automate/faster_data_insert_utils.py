"""
utils.py
Reusable helpers for all seeder scripts (categories, products, users, orders, etc).

Core idea:
- Fetch existing DB state ONCE (for uniqueness checks) using a set, not a list.
- Generate rows in Python using cheap, pooled fake-data generators.
- Insert in chunks (bounded transactions) instead of one giant executemany.

Usage in any seeder file:

    from utils import bulk_seed, unique_name_generator, pooled

    def build_row(name):
        return {
            "name": name,
            "description": pooled(desc_pool),
            ...
        }

    bulk_seed(
        engine=engine,
        table="categories",
        columns=["name", "description", "image_url", "is_deleted", "created_at", "updated_at"],
        row_builder=build_row,
        names=category_names,
        chunk_size=1000,
    )
"""

import os
import random
import sys
import time
from sqlalchemy import text


# --------------------------------------------------------------------------
# Output mode (db / csv / json / excel) — shared across all seeders
# --------------------------------------------------------------------------

VALID_OUTPUT_MODES = {"db", "csv", "json", "excel"}


def get_output_mode(default: str = "db", env_var: str = "SEED_OUTPUT") -> str:
    """
    Resolve where seeded data should go, in priority order:
      1. `python seed_x.py --output=csv`   -> CLI flag (any position)
      2. SEED_OUTPUT=csv python seed_x.py  -> env var
      3. `default` ("db")

    Accepts: db, csv, json, excel (xlsx is treated as excel).
    """
    for arg in sys.argv[1:]:
        if arg.startswith("--output="):
            val = arg.split("=", 1)[1].strip().lower()
            val = "excel" if val == "xlsx" else val
            if val in VALID_OUTPUT_MODES:
                return val

    val = os.getenv(env_var, default).strip().lower()
    val = "excel" if val == "xlsx" else val
    return val if val in VALID_OUTPUT_MODES else default


def write_output_file(table: str, rows: list, mode: str, output_dir: str = "seed_output") -> str:
    """Write generated rows to CSV/JSON/Excel instead of the database.
    Requires pandas (+ openpyxl for excel): pip install pandas openpyxl --break-system-packages
    """
    import pandas as pd

    os.makedirs(output_dir, exist_ok=True)
    path = os.path.join(output_dir, table)
    df = pd.DataFrame(rows)

    if mode == "csv":
        out_path = f"{path}.csv"
        df.to_csv(out_path, index=False)
    elif mode == "json":
        out_path = f"{path}.json"
        df.to_json(out_path, orient="records", date_format="iso", indent=2)
    elif mode == "excel":
        out_path = f"{path}.xlsx"
        df.to_excel(out_path, index=False, engine="openpyxl")
    else:
        raise ValueError(f"Unknown output mode: {mode!r} (expected one of {VALID_OUTPUT_MODES})")

    return out_path


def print_total(engine, table: str, output_mode: str | None = None):
    """Print a row-count summary, skipping the DB query gracefully when the
    seeder just wrote to a file instead of the database."""
    output_mode = (output_mode or get_output_mode()).lower()
    if output_mode != "db":
        print(f"📊 [{table}] written to file (mode={output_mode}) — DB count skipped")
        return
    try:
        print(f"📊 Total {table} : {get_total_count(engine, table):,}")
    except Exception as e:
        print(f"⚠️  Could not fetch DB count for {table}: {e}")


def fetch_ids(
    engine,
    table: str,
    id_column: str = "id",
    limit: int | None = None,
    where: str | None = None,
    output_mode: str | None = None,
    synthetic_count: int = 1000,
) -> list:
    """
    Fetch a list of IDs (typically foreign keys) from a table.

    In "db" output mode, a failed/empty query is a real problem and is
    surfaced normally (or returns []). In file-output modes (csv/json/
    excel), a missing/unreachable database is expected — generating a
    preview file shouldn't require a live Postgres instance — so this
    falls back to a synthetic sequential ID range (1..N) instead of
    crashing, letting FK-dependent seeders still produce usable output.
    """
    output_mode = (output_mode or get_output_mode()).lower()

    query = f"SELECT {id_column} FROM {table}"
    if where:
        query += f" WHERE {where}"
    if limit:
        query += " LIMIT :limit"

    try:
        with engine.begin() as conn:
            if limit:
                ids = [row[0] for row in conn.execute(text(query), {"limit": limit})]
            else:
                ids = [row[0] for row in conn.execute(text(query))]
        if ids:
            return ids
    except Exception as e:
        if output_mode == "db":
            raise
        print(f"⚠️  Could not read {table}.{id_column} from DB ({e}); "
              f"using synthetic IDs for file output.")

    if output_mode == "db":
        return []  # real DB reachable but table is genuinely empty

    n = limit or synthetic_count
    return list(range(1, n + 1))


# --------------------------------------------------------------------------
# Uniqueness / name generation
# --------------------------------------------------------------------------

def fetch_existing(conn, table: str, column: str) -> set:
    """Fetch existing values for a column as a SET (O(1) lookups)."""
    rows = conn.execute(text(f"SELECT {column} FROM {table}"))
    return {row[0] for row in rows}


def word_pool(fake, size: int = 500) -> list:
    """Pre-generate a pool of capitalized words, reused via random.choice()
    instead of calling fake.word() fresh every time (much faster)."""
    return [fake.word().capitalize() for _ in range(size)]


def unique_name_generator(
    total: int,
    existing_names: set,
    base_names: list | None = None,
    pool: list | None = None,
    suffix_range: tuple = (1, 999),
) -> list:
    """
    Generate `total` unique names fast using set-based lookups.

    - base_names: seed list you always want included first (e.g. real category
      names) if not already present.
    - pool: list of words to randomly combine into "Word Word 123" candidates.
      If None, falls back to numbered "Item {n}" style names.
    """
    seen = set(existing_names)
    names = []

    if base_names:
        for name in base_names:
            if name not in seen:
                names.append(name)
                seen.add(name)

    while len(names) < total:
        if pool:
            candidate = (
                f"{random.choice(pool)} {random.choice(pool)} "
                f"{random.randint(*suffix_range)}"
            )
        else:
            candidate = f"Item {random.randint(1, 10_000_000)}"

        if candidate not in seen:
            seen.add(candidate)
            names.append(candidate)

    return names[:total]


# --------------------------------------------------------------------------
# Pooled fake data (avoid calling slow faker providers thousands of times)
# --------------------------------------------------------------------------

def build_pool(generator_fn, size: int = 300) -> list:
    """Pre-generate `size` values using generator_fn (e.g. fake.paragraph),
    to be reused randomly across many rows instead of generating fresh
    values per row. Cuts seeding time drastically for slow providers
    (paragraphs, sentences, addresses, etc)."""
    return [generator_fn() for _ in range(size)]


def pooled(pool: list):
    """Pick a random value from a pre-built pool."""
    return random.choice(pool)


def random_datetime_pair(fake, start_date="-2y", end_date="now"):
    """Common created_at/updated_at pair generator (updated >= created)."""
    created = fake.date_time_between(start_date=start_date, end_date=end_date)
    updated = fake.date_time_between(start_date=created, end_date=end_date)
    return created, updated


# --------------------------------------------------------------------------
# Core bulk insert engine
# --------------------------------------------------------------------------

def bulk_seed(
    engine,
    table: str,
    columns: list,
    row_builder,
    items: list,
    chunk_size: int = 1000,
    label: str | None = None,
    output_mode: str | None = None,
    output_dir: str = "seed_output",
):
    """
    Generate rows and either bulk-insert them into the database, or write
    them to a CSV/JSON/Excel file — controlled globally via `--output=` /
    SEED_OUTPUT (see get_output_mode()). No changes needed in individual
    seeders: this function is the single place that decides where data goes.

    engine       : SQLAlchemy engine
    table        : target table name (also used as the output filename)
    columns      : list of column names, in the order matching row_builder output
    row_builder  : callable(item) -> dict with keys == columns
    items        : list of things to build rows from
    chunk_size   : rows per transaction (db mode only)
    label        : friendly name for progress printing (defaults to table)
    output_mode  : override the global mode for this call; normally leave
                   unset and control it globally via --output=/SEED_OUTPUT
    output_dir   : folder for file output (default: ./seed_output/)
    """
    label = label or table
    output_mode = (output_mode or get_output_mode()).lower()
    start = time.time()
    total = len(items)

    if output_mode != "db":
        rows = [row_builder(item) for item in items]
        out_path = write_output_file(table, rows, output_mode, output_dir=output_dir)
        elapsed = time.time() - start
        print(f"✅ [{label}] wrote {len(rows):,} rows to {out_path} in {elapsed:.2f}s")
        return len(rows)

    col_list = ", ".join(columns)
    placeholders = ", ".join(f":{c}" for c in columns)
    insert_sql = text(f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})")

    total_inserted = 0

    for i in range(0, total, chunk_size):
        chunk_items = items[i:i + chunk_size]
        data = [row_builder(item) for item in chunk_items]

        with engine.begin() as conn:
            conn.execute(insert_sql, data)

        total_inserted += len(data)
        print(f"  → [{label}] inserted {total_inserted:,}/{total:,}")

    elapsed = time.time() - start
    print(f"✅ [{label}] seeded {total_inserted:,} rows in {elapsed:.2f}s "
          f"({total_inserted / elapsed:,.0f} rows/sec)")

    return total_inserted


def get_total_count(engine, table: str) -> int:
    with engine.begin() as conn:
        return conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()


# --------------------------------------------------------------------------
# Dynamic count (CLI arg / env var) — shared across all seeders
# --------------------------------------------------------------------------

def get_seed_count(default: int, env_var: str = "SEED_COUNT") -> int:
    """
    Resolve how many rows to seed, in priority order:
      1. `python seed_x.py 5000`   -> CLI positional arg
      2. SEED_COUNT=5000 python seed_x.py  -> env var
      3. `default` passed by the seeder itself

    Use this in each seeder's `if __name__ == "__main__":` block:

        if __name__ == "__main__":
            seed_categories(get_seed_count(default=10000))
    """
    import sys

    if len(sys.argv) > 1:
        try:
            return int(sys.argv[1])
        except ValueError:
            pass  # fall through to env var / default

    return int(os.getenv(env_var, default))


def auto_chunk_size(count: int, floor: int = 40, ceiling: int = 2000, divisor: int = 10) -> int:
    """Pick a sensible chunk size that scales with total row count.
    Small runs (e.g. 40 banners) -> one chunk. Large runs (e.g. 50k products)
    -> capped at `ceiling` per transaction so memory/lock time stays bounded."""
    return min(ceiling, max(floor, count // divisor or floor))