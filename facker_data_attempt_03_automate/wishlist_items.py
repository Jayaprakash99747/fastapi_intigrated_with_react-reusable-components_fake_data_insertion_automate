import random
from sqlalchemy import text
from database import engine
from faster_data_insert_utils import (
    bulk_seed,
    get_total_count,
    get_seed_count,
    auto_chunk_size,
)

# Like cart_items/notifications — no single fixed count, it's per-user
# random (0-8 items each). Dynamic knob is how many users get considered.
DEFAULT_USER_LIMIT = 150
MIN_PER_USER = 0
MAX_PER_USER = 8

COLUMNS = ["user_id", "product_id"]


def seed_wishlist_items(user_limit: int = DEFAULT_USER_LIMIT):
    print(f"Generating wishlist items for up to {user_limit:,} users...")

    with engine.begin() as conn:
        user_ids = [
            row[0]
            for row in conn.execute(
                text("SELECT id FROM users LIMIT :limit"), {"limit": user_limit}
            )
        ]
        product_ids = [row[0] for row in conn.execute(text("SELECT id FROM products"))]

    if not user_ids:
        print("⚠️  No users found — seed users before wishlist_items.")
        return
    if not product_ids:
        print("⚠️  No products found — seed products before wishlist_items.")
        return

    # random.sample() per user picks DISTINCT products — the original used
    # random.choice() on each draw, which could wishlist the same product
    # twice for the same user (likely violates a (user_id, product_id)
    # uniqueness constraint, or is just duplicate junk data otherwise).
    rows_to_create = []
    for uid in user_ids:
        count = min(random.randint(MIN_PER_USER, MAX_PER_USER), len(product_ids))
        for pid in random.sample(product_ids, count):
            rows_to_create.append((uid, pid))

    if not rows_to_create:
        print("✅ Random draw produced 0 wishlist items this run — nothing to insert.")
        return

    def row_builder(item):
        uid, pid = item
        return {"user_id": uid, "product_id": pid}

    bulk_seed(
        engine=engine,
        table="wishlist_items",
        columns=COLUMNS,
        row_builder=row_builder,
        items=rows_to_create,
        chunk_size=auto_chunk_size(len(rows_to_create)),
        label="wishlist_items",
    )

    print(f"📊 Total wishlist items : {get_total_count(engine, 'wishlist_items'):,}")


if __name__ == "__main__":
    # Examples:
    #   python wishlist_items.py            -> 150 users (default)
    #   python wishlist_items.py 1000       -> 1000 users via CLI arg
    #   SEED_COUNT=1000 python wishlist_items.py  -> same, via env var
    seed_wishlist_items(get_seed_count(default=DEFAULT_USER_LIMIT))