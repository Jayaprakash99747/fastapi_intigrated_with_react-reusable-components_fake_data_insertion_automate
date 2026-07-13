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

# Like cart_items — no single fixed "count", it's per-user random (2-6 each).
# The dynamic knob here is how many users get notifications.
DEFAULT_USER_LIMIT = 200
MIN_PER_USER = 2
MAX_PER_USER = 6

COLUMNS = [
    "recipient_id", "type", "title", "message",
    "is_read", "is_broadcast", "created_at",
]


def seed_notifications(user_limit: int = DEFAULT_USER_LIMIT):
    print(f"Generating notifications for up to {user_limit:,} users...")

    with engine.begin() as conn:
        user_ids = [
            row[0]
            for row in conn.execute(
                text("SELECT id FROM users LIMIT :limit"), {"limit": user_limit}
            )
        ]

        # Fetch actual enum values from DB — never hardcode (kept from original,
        # this part was already correct).
        valid_types = [
            row[0]
            for row in conn.execute(
                text("SELECT unnest(enum_range(NULL::notificationtype))")
            )
        ]

    if not user_ids:
        print("⚠️  No users found — seed users before notifications.")
        return
    if not valid_types:
        print("⚠️  No notificationtype enum values found — check your schema.")
        return

    print(f"Valid notification types: {valid_types}")

    # Precompute the flat list of "slots" to fill: each user gets a random
    # number of notifications, same fix as cart_items.py — avoids one
    # INSERT per notification inside a nested Python loop.
    slots = [
        uid
        for uid in user_ids
        for _ in range(random.randint(MIN_PER_USER, MAX_PER_USER))
    ]

    pool_size = min(1000, max(200, len(slots) // 5))
    title_pool = build_pool(lambda: fake.sentence(nb_words=4).rstrip("."), pool_size)
    message_pool = build_pool(lambda: fake.paragraph(nb_sentences=1), pool_size)

    def row_builder(uid):
        return {
            "recipient_id": uid,
            "type": random.choice(valid_types),
            "title": pooled(title_pool),
            "message": pooled(message_pool),
            "is_read": random.choice([True, False]),
            "is_broadcast": False,
            "created_at": datetime.utcnow(),
        }

    bulk_seed(
        engine=engine,
        table="notifications",
        columns=COLUMNS,
        row_builder=row_builder,
        items=slots,
        chunk_size=auto_chunk_size(len(slots)),
        label="notifications",
    )

    print(f"📊 Total notifications : {get_total_count(engine, 'notifications'):,}")


if __name__ == "__main__":
    # Examples:
    #   python notifications.py            -> 200 users (default)
    #   python notifications.py 1000       -> 1000 users via CLI arg
    #   SEED_COUNT=1000 python notifications.py  -> same, via env var
    seed_notifications(get_seed_count(default=DEFAULT_USER_LIMIT))