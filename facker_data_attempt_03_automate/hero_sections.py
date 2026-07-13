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

DEFAULT_HERO_SECTIONS = 6  # override via CLI arg or SEED_COUNT env var

COLUMNS = [
    "title", "description", "primary_button_text", "primary_button_url",
    "background_image", "is_active", "display_order", "created_at",
    "updated_at", "is_deleted",
]


def seed_hero_sections(total: int = DEFAULT_HERO_SECTIONS):
    print(f"Generating {total:,} hero sections...")

    with engine.begin() as conn:
        last_display_order = conn.execute(
            text("SELECT COALESCE(MAX(display_order), 0) FROM hero_sections")
        ).scalar()

    pool_size = min(200, max(20, total))
    title_pool = build_pool(lambda: fake.sentence(nb_words=6).rstrip("."), pool_size)
    desc_pool = build_pool(lambda: fake.paragraph(nb_sentences=3), pool_size)

    def row_builder(i):
        now = datetime.utcnow()
        return {
            "title": pooled(title_pool),
            "description": pooled(desc_pool),
            "primary_button_text": "Shop Now",
            "primary_button_url": "/shop",
            "background_image": f"https://picsum.photos/id/{random.randint(500, 700)}/1920/1080",
            "is_active": True,
            "display_order": last_display_order + i + 1,
            "created_at": now,
            "updated_at": now,
            "is_deleted": False,
        }

    bulk_seed(
        engine=engine,
        table="hero_sections",
        columns=COLUMNS,
        row_builder=row_builder,
        items=list(range(total)),
        chunk_size=auto_chunk_size(total),
        label="hero_sections",
    )

    print(f"📊 Total hero sections : {get_total_count(engine, 'hero_sections'):,}")


if __name__ == "__main__":
    # Examples:
    #   python hero_sections.py            -> 6 (default)
    #   python hero_sections.py 20         -> 20 via CLI arg
    #   SEED_COUNT=20 python hero_sections.py  -> same, via env var
    seed_hero_sections(get_seed_count(default=DEFAULT_HERO_SECTIONS))