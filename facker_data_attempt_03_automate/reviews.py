import os
import random
import sys
from datetime import datetime
from sqlalchemy import text
from database import engine
from fake_data import fake
from faster_data_insert_utils import build_pool, pooled, bulk_seed, get_total_count, auto_chunk_size

MIN_REVIEWS_PER_PRODUCT = 2
MAX_REVIEWS_PER_PRODUCT = 6

COLUMNS = [
    "product_id", "user_id", "rating", "comment",
    "is_verified_purchase", "created_at", "updated_at",
]


def seed_reviews(product_limit: int = None):
    """
    Create 2-6 reviews per product that doesn't already have any, from
    random distinct users. Like inventory.py/product_images.py, this fills
    the gap rather than seeding a flat count. `product_limit` is optional,
    for testing on a subset of pending products.
    """
    print("Generating reviews...")

    with engine.begin() as conn:
        product_ids = [row[0] for row in conn.execute(text("SELECT id FROM products"))]
        user_ids = [row[0] for row in conn.execute(text("SELECT id FROM users"))]
        products_with_reviews = {
            row[0] for row in conn.execute(text("SELECT DISTINCT product_id FROM reviews"))
        }

    if not product_ids or not user_ids:
        print("⚠️  Missing products or users — seed those first.")
        return

    pending_products = [pid for pid in product_ids if pid not in products_with_reviews]

    if product_limit is not None:
        pending_products = pending_products[:product_limit]

    if not pending_products:
        print("✅ Every product already has reviews — nothing to do.")
        return

    # random.sample() picks N distinct users directly without shuffling the
    # entire user list per product — the original did copy()+shuffle() on
    # potentially thousands of users just to pick 2-6, which is O(products
    # x users) wasted work at scale.
    rows_to_create = []
    for pid in pending_products:
        num_reviews = min(random.randint(MIN_REVIEWS_PER_PRODUCT, MAX_REVIEWS_PER_PRODUCT), len(user_ids))
        reviewers = random.sample(user_ids, num_reviews)
        for uid in reviewers:
            rows_to_create.append((pid, uid))

    comment_pool = build_pool(
        lambda: fake.sentence(nb_words=8),
        size=min(1000, max(300, len(rows_to_create) // 20)),
    )

    def row_builder(item):
        pid, uid = item
        now = datetime.utcnow()
        return {
            "product_id": pid,
            "user_id": uid,
            "rating": random.randint(3, 5),
            "comment": pooled(comment_pool),
            "is_verified_purchase": True,
            "created_at": now,
            "updated_at": now,
        }

    bulk_seed(
        engine=engine,
        table="reviews",
        columns=COLUMNS,
        row_builder=row_builder,
        items=rows_to_create,
        chunk_size=auto_chunk_size(len(rows_to_create)),
        label="reviews",
    )

    print(f"📊 Total reviews : {get_total_count(engine, 'reviews'):,}")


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
    #   python reviews.py            -> fills reviews for all pending products
    #   python reviews.py 500        -> only the first 500 pending products
    #   SEED_COUNT=500 python reviews.py  -> same, via env var
    seed_reviews(_resolve_limit())