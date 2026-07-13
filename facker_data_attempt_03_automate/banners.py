import random
from datetime import datetime
from sqlalchemy import text
from database import engine
from fake_data import fake

from faster_data_insert_utils import build_pool, pooled, bulk_seed, get_total_count, get_seed_count, auto_chunk_size

DEFAULT_COUNT = 40  # baseline for testing; override via CLI arg or SEED_COUNT env var
COLUMNS = [
    "title", "description", "primary_button_text", "primary_button_url",
    "secondary_button_text", "secondary_button_url", "card_title",
    "card_description", "background_image", "hero_image",
    "is_active", "is_deleted", "display_order", "deleted_at",
    "created_at", "updated_at",
]


def seed_banners(count: int = DEFAULT_COUNT):
    print(f"Seeding {count:,} banners...")
    chunk_size = auto_chunk_size(count)

    with engine.begin() as conn:
        last_display_order = conn.execute(
            text("SELECT COALESCE(MAX(display_order), 0) FROM banners")
        ).scalar()

    # Pre-generate pools for the slower faker providers (paragraphs/sentences).
    # Pool size scales with count (more rows -> more variety) but is capped
    # so generation stays fast even for very large runs.
    pool_size = min(500, max(40, count // 5))
    title_pool = build_pool(lambda: fake.sentence(nb_words=4).rstrip("."), pool_size)
    desc_pool = build_pool(lambda: fake.paragraph(nb_sentences=2), pool_size)
    card_title_pool = build_pool(lambda: fake.sentence(nb_words=3).rstrip("."), pool_size)
    card_desc_pool = build_pool(lambda: fake.sentence(nb_words=8), pool_size)
    slug_pool = build_pool(lambda: fake.slug(), pool_size + 20)

    def row_builder(i):
        now = datetime.utcnow()
        return {
            "title": pooled(title_pool),
            "description": pooled(desc_pool),
            "primary_button_text": random.choice(
                ["Shop Now", "Learn More", "Get Started", "View Deals"]
            ),
            "primary_button_url": f"https://example.com/{pooled(slug_pool)}",
            "secondary_button_text": random.choice(
                ["See More", "Explore", "Discover", None]
            ),
            "secondary_button_url": f"https://example.com/{pooled(slug_pool)}",
            "card_title": pooled(card_title_pool),
            "card_description": pooled(card_desc_pool),
            "background_image": f"https://picsum.photos/id/{random.randint(10, 200)}/1200/400",
            "hero_image": f"https://picsum.photos/id/{random.randint(201, 400)}/600/600",
            "is_active": last_display_order == 0 and i == 0,
            "is_deleted": False,
            "display_order": last_display_order + i + 1,
            "deleted_at": None,
            "created_at": now,
            "updated_at": now,
        }

    bulk_seed(
        engine=engine,
        table="banners",
        columns=COLUMNS,
        row_builder=row_builder,
        items=list(range(count)),
        chunk_size=chunk_size,
        label="banners",
    )

    print(f"📊 Total banners : {get_total_count(engine, 'banners'):,}")


if __name__ == "__main__":
    # Examples:
    #   python seed_banners.py            -> 40 (default)
    #   python seed_banners.py 500        -> 500 via CLI arg
    #   SEED_COUNT=500 python seed_banners.py  -> 500 via env var
    seed_banners(get_seed_count(default=DEFAULT_COUNT))