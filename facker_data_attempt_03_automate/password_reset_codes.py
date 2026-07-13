from datetime import datetime, timedelta
from sqlalchemy import text
from database import engine
from fake_data import fake
from faster_data_insert_utils import (
    bulk_seed,
    get_total_count,
    get_seed_count,
    auto_chunk_size,
)

# One row per user (a user requesting a password reset) — dynamic knob is
# how many users get a reset code, not an independent row count.
DEFAULT_USER_LIMIT = 100

COLUMNS = ["user_id", "reset_code", "expires_at", "is_used", "created_at"]


def seed_password_reset_codes(user_limit: int = DEFAULT_USER_LIMIT):
    print(f"Generating password reset codes for up to {user_limit:,} users...")

    with engine.begin() as conn:
        user_ids = [
            row[0]
            for row in conn.execute(
                text("SELECT id FROM users LIMIT :limit"), {"limit": user_limit}
            )
        ]

    if not user_ids:
        print("⚠️  No users found — seed users before password_reset_codes.")
        return

    def row_builder(uid):
        now = datetime.utcnow()
        return {
            "user_id": uid,
            "reset_code": fake.bothify("######"),
            "expires_at": now + timedelta(hours=1),
            "is_used": False,
            "created_at": now,
        }

    bulk_seed(
        engine=engine,
        table="password_reset_codes",
        columns=COLUMNS,
        row_builder=row_builder,
        items=user_ids,
        chunk_size=auto_chunk_size(len(user_ids)),
        label="password_reset_codes",
    )

    print(f"📊 Total password reset codes : {get_total_count(engine, 'password_reset_codes'):,}")


if __name__ == "__main__":
    # Examples:
    #   python password_reset_codes.py            -> 100 users (default)
    #   python password_reset_codes.py 500        -> 500 via CLI arg
    #   SEED_COUNT=500 python password_reset_codes.py  -> same, via env var
    seed_password_reset_codes(get_seed_count(default=DEFAULT_USER_LIMIT))