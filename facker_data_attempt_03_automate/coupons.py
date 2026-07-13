import random
from datetime import datetime
from sqlalchemy import text
from database import engine
from fake_data import fake

from faster_data_insert_utils import (
    fetch_existing,
    bulk_seed,
    get_total_count,
    get_seed_count,
    auto_chunk_size,
)

DEFAULT_COUPONS = 100  # override via CLI arg or SEED_COUNT env var

COLUMNS = [
    "code", "discount_percent", "max_uses", "current_uses",
    "min_order_amount", "is_active", "expiry_date", "created_at", "updated_at",
]

DISCOUNTS = [10, 15, 20, 25, 30, 40]


def unique_coupon_codes(total: int, existing_codes: set) -> list:
    """Generate `total` unique coupon codes using a set for O(1) lookups.
    The original used a fixed 4-digit bothify pattern (####) — only 10,000
    possible combinations — so any run generating a few thousand coupons, or
    a second run without truncating, risks collisions/duplicate-key errors.
    This widens the pattern automatically once the 4-digit space gets tight."""
    seen = set(existing_codes)
    codes = []

    # Stick with 4 digits while there's plenty of headroom; widen if the
    # requested total starts approaching the 10,000-combination ceiling.
    pattern = "####" if total < 3000 else "######"

    while len(codes) < total:
        candidate = f"SAVE{fake.bothify(pattern)}"
        if candidate not in seen:
            seen.add(candidate)
            codes.append(candidate)

    return codes


def seed_coupons(total: int = DEFAULT_COUPONS):
    print(f"Generating {total:,} coupons...")
    chunk_size = auto_chunk_size(total)

    with engine.begin() as conn:
        existing_codes = fetch_existing(conn, "coupons", "code")

    codes = unique_coupon_codes(total, existing_codes)

    def row_builder(code):
        now = datetime.utcnow()
        return {
            "code": code,
            "discount_percent": random.choice(DISCOUNTS),
            "max_uses": random.randint(100, 5000),
            "current_uses": 0,
            "min_order_amount": random.randint(500, 5000),
            "is_active": True,
            "expiry_date": fake.date_time_between(start_date="now", end_date="+1y"),
            "created_at": now,
            "updated_at": now,
        }

    bulk_seed(
        engine=engine,
        table="coupons",
        columns=COLUMNS,
        row_builder=row_builder,
        items=codes,
        chunk_size=chunk_size,
        label="coupons",
    )

    print(f"📊 Total coupons : {get_total_count(engine, 'coupons'):,}")


if __name__ == "__main__":
    # Examples:
    #   python seed_coupons.py            -> 100 (default)
    #   python seed_coupons.py 2000       -> 2000 via CLI arg
    #   SEED_COUNT=2000 python seed_coupons.py  -> same, via env var
    seed_coupons(get_seed_count(default=DEFAULT_COUPONS))