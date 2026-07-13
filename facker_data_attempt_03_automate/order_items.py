import os
import random
import sys
from datetime import datetime
from sqlalchemy import text
from database import engine
from faster_data_insert_utils import bulk_seed, get_total_count, auto_chunk_size

MIN_ITEMS_PER_ORDER = 1
MAX_ITEMS_PER_ORDER = 5

COLUMNS = [
    "order_id", "product_id", "quantity", "unit_price",
    "discount_amount", "tax_amount", "created_at",
]


def seed_order_items(order_limit: int = None):
    """
    Create 1-5 order_items per order that doesn't already have any.

    Like inventory.py, this is a "fill the gap" seeder rather than a flat
    count — the original looped over EVERY order unconditionally, so
    re-running it would double up items on orders that already had them.
    `order_limit` is optional, for testing on a subset of pending orders.
    """
    print("Generating order items...")

    with engine.begin() as conn:
        order_ids = [row[0] for row in conn.execute(text("SELECT id FROM orders"))]
        product_ids = [row[0] for row in conn.execute(text("SELECT id FROM products"))]
        orders_with_items = {
            row[0] for row in conn.execute(text("SELECT DISTINCT order_id FROM order_items"))
        }

    if not order_ids or not product_ids:
        print("⚠️  Missing orders or products — seed those first.")
        return

    pending_orders = [oid for oid in order_ids if oid not in orders_with_items]

    if order_limit is not None:
        pending_orders = pending_orders[:order_limit]

    if not pending_orders:
        print("✅ Every order already has order_items — nothing to do.")
        return

    # Precompute the flat list of "slots" to fill: each pending order gets
    # a random number of items, same fix as cart_items.py/notifications.py —
    # avoids one INSERT per item inside a nested per-order loop.
    slots = [
        oid
        for oid in pending_orders
        for _ in range(random.randint(MIN_ITEMS_PER_ORDER, MAX_ITEMS_PER_ORDER))
    ]

    def row_builder(oid):
        pid = random.choice(product_ids)
        qty = random.randint(1, 4)
        price = round(random.uniform(100, 5000), 2)
        return {
            "order_id": oid,
            "product_id": pid,
            "quantity": qty,
            "unit_price": price,
            "discount_amount": 0,
            "tax_amount": round(price * qty * 0.18, 2),
            "created_at": datetime.utcnow(),
        }

    bulk_seed(
        engine=engine,
        table="order_items",
        columns=COLUMNS,
        row_builder=row_builder,
        items=slots,
        chunk_size=auto_chunk_size(len(slots)),
        label="order_items",
    )

    print(f"📊 Total order items : {get_total_count(engine, 'order_items'):,}")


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
    #   python order_items.py            -> fills items for all pending orders
    #   python order_items.py 500        -> only the first 500 pending orders
    #   SEED_COUNT=500 python order_items.py  -> same, via env var
    seed_order_items(_resolve_limit())