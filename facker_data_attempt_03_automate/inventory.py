import os
import random
import sys
from datetime import datetime
from sqlalchemy import text
from database import engine
from faster_data_insert_utils import bulk_seed, get_total_count, auto_chunk_size

COLUMNS = [
    "product_id", "stock_in", "stock_out", "available_stock",
    "reorder_level", "last_updated", "created_at",
]


def seed_inventory(limit: int = None):
    """
    Create one inventory row per product that doesn't already have one.

    Unlike users/orders/products, inventory is a 1:1 join with products —
    there's no independent "count" to seed, it's bounded by how many
    products exist. `limit` is optional and only useful for testing on a
    subset; leave it unset to cover all products missing inventory.
    """
    print("Generating inventory...")

    with engine.begin() as conn:
        product_ids = [row[0] for row in conn.execute(text("SELECT id FROM products"))]
        # Products that already have inventory — skip these so re-running
        # this seeder is idempotent instead of creating duplicate rows
        # (the original always looped over ALL products, unconditionally).
        existing_product_ids = {
            row[0] for row in conn.execute(text("SELECT product_id FROM inventory"))
        }

    if not product_ids:
        print("⚠️  No products found — seed products before inventory.")
        return

    pending = [pid for pid in product_ids if pid not in existing_product_ids]

    if limit is not None:
        pending = pending[:limit]

    if not pending:
        print("✅ Every product already has an inventory row — nothing to do.")
        return

    def row_builder(pid):
        stock = random.randint(20, 300)
        now = datetime.utcnow()
        return {
            "product_id": pid,
            "stock_in": stock,
            "stock_out": 0,
            "available_stock": stock,
            "reorder_level": 20,
            "last_updated": now,
            "created_at": now,
        }

    bulk_seed(
        engine=engine,
        table="inventory",
        columns=COLUMNS,
        row_builder=row_builder,
        items=pending,
        chunk_size=auto_chunk_size(len(pending)),
        label="inventory",
    )

    print(f"📊 Total inventory rows : {get_total_count(engine, 'inventory'):,}")


def _resolve_limit():
    """Like get_seed_count, but supports 'no limit' as the default —
    get_seed_count() calls int(default) internally and breaks on None."""
    if len(sys.argv) > 1:
        try:
            return int(sys.argv[1])
        except ValueError:
            pass
    env_val = os.getenv("SEED_COUNT")
    return int(env_val) if env_val else None


if __name__ == "__main__":
    # Examples:
    #   python inventory.py            -> one row per product missing inventory
    #   python inventory.py 500        -> only the first 500 pending products
    #   SEED_COUNT=500 python inventory.py  -> same, via env var
    seed_inventory(_resolve_limit())