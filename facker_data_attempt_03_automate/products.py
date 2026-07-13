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

DEFAULT_PRODUCTS = 10000  # override via CLI arg or SEED_COUNT env var

COLUMNS = [
    "category_id", "name", "description", "brand", "sku", "price",
    "discount_percent", "gst_percent", "rating", "stock_quantity",
    "is_available", "is_featured", "is_deleted", "created_at", "updated_at",
]

BRANDS = [
    "TestBrand", "Nova", "Zenith", "Urban Edge", "Prime Goods",
    "BlueWave", "Everline", "CraftCore", "Nimbus", "Solstice",
]


def seed_products(total: int = DEFAULT_PRODUCTS):
    print("=== PRODUCTS SEEDING STARTED ===")

    with engine.begin() as conn:
        category_ids = [row[0] for row in conn.execute(text("SELECT id FROM categories"))]

    print(f"Categories found: {len(category_ids)}")
    if not category_ids:
        print("⚠️  No categories found — seed categories before products.")
        return

    chunk_size = auto_chunk_size(total)

    # Offset SKU/name index by existing row count so re-running never collides
    # with a previous run's SKUs (the original always started at P0, which
    # would throw a unique-constraint error on SKU for every row on a re-run).
    existing_count = get_total_count(engine, "products")

    desc_pool = build_pool(
        lambda: fake.paragraph(nb_sentences=3),
        size=min(1000, max(300, total // 30)),
    )
    word_pool_for_names = build_pool(lambda: fake.word().capitalize(), 500)

    def row_builder(i):
        idx = existing_count + i
        now = datetime.utcnow()
        price = round(random.uniform(99, 25000), 2)

        return {
            "category_id": random.choice(category_ids),  # spread across ALL categories
            "name": f"{pooled(word_pool_for_names)} {pooled(word_pool_for_names)} {idx}",
            "description": pooled(desc_pool),
            "brand": random.choice(BRANDS),
            "sku": f"P{idx:08d}",
            "price": price,
            "discount_percent": random.choice([0, 0, 5, 10, 15, 20, 25, 30]),
            "gst_percent": random.choice([5, 12, 18, 28]),
            "rating": round(random.uniform(2.5, 5.0), 1),
            "stock_quantity": random.randint(0, 500),
            "is_available": random.choice([True, True, True, False]),
            "is_featured": random.choice([True, False, False, False]),
            "is_deleted": False,
            "created_at": now,
            "updated_at": now,
        }

    bulk_seed(
        engine=engine,
        table="products",
        columns=COLUMNS,
        row_builder=row_builder,
        items=list(range(total)),
        chunk_size=chunk_size,
        label="products",
    )

    print(f"📊 Total products : {get_total_count(engine, 'products'):,}")


if __name__ == "__main__":
    # Examples:
    #   python seed_products.py            -> 10,000 (default)
    #   python seed_products.py 100000     -> 100,000 via CLI arg
    #   SEED_COUNT=100000 python seed_products.py  -> same, via env var
    seed_products(get_seed_count(default=DEFAULT_PRODUCTS))