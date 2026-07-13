import random
from datetime import datetime
from sqlalchemy import text
from database import engine
from fake_data import fake

from faster_data_insert_utils import (
    build_pool,
    pooled,
    bulk_seed,
    get_total_count,
    get_seed_count,
    auto_chunk_size,
)

DEFAULT_ORDERS = 50000  # override via CLI arg or SEED_COUNT env var

COLUMNS = [
    "user_id", "order_number", "status", "total_amount", "tax_amount",
    "discount_amount", "shipping_address", "created_at", "updated_at",
]

STATUSES = ["PENDING", "CONFIRMED", "SHIPPED", "DELIVERED"]


def seed_orders(total: int = DEFAULT_ORDERS):
    print(f"Generating {total:,} orders...")
    chunk_size = auto_chunk_size(total)

    with engine.begin() as conn:
        user_ids = [row[0] for row in conn.execute(text("SELECT id FROM users"))]

    if not user_ids:
        print("⚠️  No users found — seed users before orders.")
        return

    # Offset order_number by existing row count, same fix as seed_users.py:
    # a fixed 0..TOTAL range collides with itself on every re-run (every
    # insert throws a unique-constraint error, silently swallowed by the
    # original try/except, so re-runs looked successful but inserted 0 rows).
    existing_count = get_total_count(engine, "orders")

    address_pool = build_pool(
        lambda: fake.address().replace("\n", ", "),
        size=min(1000, max(200, total // 20)),
    )

    def row_builder(i):
        idx = existing_count + i
        now = datetime.utcnow()
        total_amount = random.uniform(300, 20000)

        return {
            "user_id": random.choice(user_ids),
            "order_number": f"ORD-{idx:08d}",
            "status": random.choice(STATUSES),
            "total_amount": total_amount,
            "tax_amount": total_amount * 0.18,
            "discount_amount": 0,
            "shipping_address": pooled(address_pool),
            "created_at": now,
            "updated_at": now,
        }

    bulk_seed(
        engine=engine,
        table="orders",
        columns=COLUMNS,
        row_builder=row_builder,
        items=list(range(total)),
        chunk_size=chunk_size,
        label="orders",
    )

    print(f"📊 Total orders : {get_total_count(engine, 'orders'):,}")


if __name__ == "__main__":
    # Examples:
    #   python seed_orders.py            -> 50,000 (default)
    #   python seed_orders.py 200000     -> 200,000 via CLI arg
    #   SEED_COUNT=200000 python seed_orders.py  -> same, via env var
    seed_orders(get_seed_count(default=DEFAULT_ORDERS))