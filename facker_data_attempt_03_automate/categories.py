import random
from database import engine
from fake_data import fake

from faster_data_insert_utils import (
    fetch_existing,
    word_pool,
    unique_name_generator,
    build_pool,
    pooled,
    random_datetime_pair,
    bulk_seed,
    get_total_count,
    get_seed_count,
    auto_chunk_size,
)

DEFAULT_CATEGORIES = 10000  # override via CLI arg or SEED_COUNT env var

BASE_CATEGORIES = [
    "Electronics", "Fashion", "Home & Kitchen", "Beauty & Personal Care",
    "Sports & Fitness", "Books", "Toys & Games", "Automotive", "Health",
    "Jewelry", "Footwear", "Furniture", "Groceries", "Stationery",
    "Pet Supplies", "Mobile Accessories", "Computer Accessories",
    "Cameras", "Audio", "Wearables",
]


def seed_categories(total: int = DEFAULT_CATEGORIES):
    print(f"Generating {total:,} categories...")
    chunk_size = auto_chunk_size(total)

    with engine.begin() as conn:
        existing_names = fetch_existing(conn, "categories", "name")

    # Word pool scales with total (more rows -> more unique combos needed)
    pool = word_pool(fake, size=min(2000, max(500, total // 10)))
    category_names = unique_name_generator(
        total=total,
        existing_names=existing_names,
        base_names=BASE_CATEGORIES,
        pool=pool,
    )

    desc_pool = build_pool(
        lambda: fake.paragraph(nb_sentences=3),
        size=min(1000, max(300, total // 30)),
    )

    def row_builder(name):
        created, updated = random_datetime_pair(fake)
        return {
            "name": name,
            "description": pooled(desc_pool),
            "image_url": f"https://picsum.photos/id/{random.randint(100, 300)}/600/400",
            "is_deleted": False,
            "created_at": created,
            "updated_at": updated,
        }

    bulk_seed(
        engine=engine,
        table="categories",
        columns=["name", "description", "image_url", "is_deleted", "created_at", "updated_at"],
        row_builder=row_builder,
        items=category_names,
        chunk_size=chunk_size,
        label="categories",
    )

    print(f"📊 Total categories : {get_total_count(engine, 'categories'):,}")


if __name__ == "__main__":
    # Examples:
    #   python seed_categories.py            -> 10,000 (default)
    #   python seed_categories.py 100000     -> 100,000 via CLI arg
    #   SEED_COUNT=100000 python seed_categories.py  -> same, via env var
    seed_categories(get_seed_count(default=DEFAULT_CATEGORIES))