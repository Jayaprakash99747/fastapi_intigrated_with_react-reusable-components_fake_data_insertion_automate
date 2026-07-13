"""
check_counts.py
Prints row counts for all seeded tables. Run this on demand — it's separate
from database.py so importing `database` in a seeder never triggers queries
as a side effect.

Usage:
    python check_counts.py
    python check_counts.py users orders          # check specific tables only
"""

import sys
from database import engine
from faster_data_insert_utils import get_total_count

DEFAULT_TABLES = [
    "users", "categories", "products", "orders",
    "cart_items", "coupons", "banners", "reviews",
]


def check_counts(tables: list = None):
    tables = tables or DEFAULT_TABLES
    print(f"✅ Connected to database, checking {len(tables)} tables...\n")

    for table in tables:
        try:
            count = get_total_count(engine, table)
            print(f"  {table:<15} : {count:,} records")
        except Exception as e:
            print(f"  {table:<15} : ⚠️  error — {e}")


if __name__ == "__main__":
    requested = sys.argv[1:] or None
    check_counts(requested)