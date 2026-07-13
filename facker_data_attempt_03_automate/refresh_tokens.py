import random
from datetime import datetime, timedelta
from sqlalchemy import text
from database import engine
from fake_data import  fake
from faster_data_insert_utils import (
    bulk_seed,
    get_total_count,
    get_seed_count,
    auto_chunk_size,
)

# Like cart_items/notifications — no single fixed count, it's per-user
# random (0-2 tokens each). Dynamic knob is how many users get considered.
DEFAULT_USER_LIMIT = 300
MIN_PER_USER = 0
MAX_PER_USER = 2

COLUMNS = ["user_id", "token", "expires_at", "is_revoked", "created_at"]


def seed_refresh_tokens(user_limit: int = DEFAULT_USER_LIMIT):
    print(f"Generating refresh tokens for up to {user_limit:,} users...")

    with engine.begin() as conn:
        user_ids = [
            row[0]
            for row in conn.execute(
                text("SELECT id FROM users LIMIT :limit"), {"limit": user_limit}
            )
        ]

    if not user_ids:
        print("⚠️  No users found — seed users before refresh_tokens.")
        return

    # Precompute the flat list of "slots" to fill: each user gets a random
    # number of tokens, same fix as cart_items.py/notifications.py — avoids
    # one INSERT per token inside a nested per-user loop.
    slots = [
        uid
        for uid in user_ids
        for _ in range(random.randint(MIN_PER_USER, MAX_PER_USER))
    ]

    if not slots:
        print("✅ Random draw produced 0 tokens this run — nothing to insert.")
        return

    def row_builder(uid):
        now = datetime.utcnow()
        return {
            "user_id": uid,
            "token": fake.uuid4(),
            "expires_at": now + timedelta(days=30),
            "is_revoked": random.choice([False, False, True]),
            "created_at": now,
        }

    bulk_seed(
        engine=engine,
        table="refresh_tokens",
        columns=COLUMNS,
        row_builder=row_builder,
        items=slots,
        chunk_size=auto_chunk_size(len(slots)),
        label="refresh_tokens",
    )

    print(f"📊 Total refresh tokens : {get_total_count(engine, 'refresh_tokens'):,}")


if __name__ == "__main__":
    # Examples:
    #   python refresh_tokens.py            -> 300 users (default)
    #   python refresh_tokens.py 1000       -> 1000 users via CLI arg
    #   SEED_COUNT=1000 python refresh_tokens.py  -> same, via env var
    seed_refresh_tokens(get_seed_count(default=DEFAULT_USER_LIMIT))