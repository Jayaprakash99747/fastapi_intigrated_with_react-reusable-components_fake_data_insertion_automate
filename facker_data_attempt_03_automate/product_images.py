import os
import random
import sys
from datetime import datetime
from sqlalchemy import text
from database import engine
from faster_data_insert_utils import bulk_seed, get_total_count, auto_chunk_size

MIN_IMAGES_PER_PRODUCT = 1
MAX_IMAGES_PER_PRODUCT = 4

COLUMNS = ["product_id", "image_url", "is_primary", "created_at"]


def seed_product_images(product_limit: int = None):
    """
    Create 1-4 images per product that doesn't already have any (first one
    marked as primary). Like inventory.py, this fills the gap rather than
    seeding a flat count. `product_limit` is optional, for testing on a
    subset of pending products.
    """
    print("Generating product images...")

    with engine.begin() as conn:
        product_ids = [row[0] for row in conn.execute(text("SELECT id FROM products"))]
        products_with_images = {
            row[0] for row in conn.execute(text("SELECT DISTINCT product_id FROM product_images"))
        }

    if not product_ids:
        print("⚠️  No products found — seed products before product_images.")
        return

    pending_products = [pid for pid in product_ids if pid not in products_with_images]

    if product_limit is not None:
        pending_products = pending_products[:product_limit]

    if not pending_products:
        print("✅ Every product already has images — nothing to do.")
        return

    # Build (product_id, is_primary) rows upfront so bulk_seed gets a flat
    # list — same fix as cart_items.py/notifications.py: avoids one INSERT
    # per image inside a nested per-product loop.
    rows_to_create = []
    for pid in pending_products:
        image_count = random.randint(MIN_IMAGES_PER_PRODUCT, MAX_IMAGES_PER_PRODUCT)
        for idx in range(image_count):
            rows_to_create.append((pid, idx == 0))  # first image is primary

    def row_builder(item):
        pid, is_primary = item
        return {
            "product_id": pid,
            "image_url": f"https://picsum.photos/id/{random.randint(100, 400)}/800/800",
            "is_primary": is_primary,
            "created_at": datetime.utcnow(),
        }

    bulk_seed(
        engine=engine,
        table="product_images",
        columns=COLUMNS,
        row_builder=row_builder,
        items=rows_to_create,
        chunk_size=auto_chunk_size(len(rows_to_create)),
        label="product_images",
    )

    print(f"📊 Total product images : {get_total_count(engine, 'product_images'):,}")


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
    #   python product_images.py            -> fills images for all pending products
    #   python product_images.py 500        -> only the first 500 pending products
    #   SEED_COUNT=500 python product_images.py  -> same, via env var
    seed_product_images(_resolve_limit())