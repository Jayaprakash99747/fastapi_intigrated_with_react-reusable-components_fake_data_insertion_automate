import random
from sqlalchemy import text
from database import engine
from fake_data import fake

from faster_data_insert_utils import bulk_seed, get_total_count, get_seed_count, auto_chunk_size

# How many users to generate cart items for (each gets 0-MAX_ITEMS_PER_USER items).
DEFAULT_USER_LIMIT = 200
MAX_ITEMS_PER_USER = 5

COLUMNS = ["user_id", "product_id", "quantity"]


def seed_cart_items(user_limit: int = DEFAULT_USER_LIMIT):
    print(f"Generating cart items for up to {user_limit:,} users...")

    with engine.begin() as conn:
        user_ids = [
            row[0]
            for row in conn.execute(
                text("SELECT id FROM users LIMIT :limit"), {"limit": user_limit}
            )
        ]
        product_ids = [row[0] for row in conn.execute(text("SELECT id FROM products"))]

    if not product_ids:
        print("⚠️  No products found — seed products before cart_items.")
        return

    # Precompute the flat list of "slots" to fill: each user gets a random
    # number of cart items (0-MAX_ITEMS_PER_USER). This gives bulk_seed a
    # single flat `items` list (one user_id per row to insert) instead of
    # a nested per-user loop of individual INSERTs.
    slots = [
        uid
        for uid in user_ids
        for _ in range(random.randint(0, MAX_ITEMS_PER_USER))
    ]

    def row_builder(uid):
        return {
            "user_id": uid,
            "product_id": random.choice(product_ids),
            "quantity": random.randint(1, 4),
        }

    bulk_seed(
        engine=engine,
        table="cart_items",
        columns=COLUMNS,
        row_builder=row_builder,
        items=slots,
        chunk_size=auto_chunk_size(len(slots)),
        label="cart_items",
    )

    print(f"📊 Total cart items : {get_total_count(engine, 'cart_items'):,}")


if __name__ == "__main__":
    # Examples:
    #   python cart_items.py             -> 200 users (default)
    #   python cart_items.py 1000        -> 1000 users via CLI arg
    #   SEED_COUNT=1000 python cart_items.py   -> 1000 users via env var
    seed_cart_items(get_seed_count(default=DEFAULT_USER_LIMIT))