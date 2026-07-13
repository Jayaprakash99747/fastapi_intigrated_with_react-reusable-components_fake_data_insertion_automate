import random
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

DEFAULT_USERS = 10000  # override via CLI arg or SEED_COUNT env var

COLUMNS = [
    "username", "email", "password", "role", "phone", "address", "city",
    "state", "pincode", "profile_image", "is_active", "is_email_verified",
    "last_login", "created_at", "updated_at", "google_id", "provider",
]


def seed_users(total: int = DEFAULT_USERS):
    print(f"Generating {total:,} users...")
    chunk_size = auto_chunk_size(total)

    with engine.begin() as conn:
        # Offset the row index by how many users already exist, so re-running
        # this seeder never collides with previously generated usernames/emails
        # (the original always started at i=0, which breaks on a second run).
        existing_count = get_total_count(engine, "users")
        has_admin = conn.execute(
            text("SELECT EXISTS(SELECT 1 FROM users WHERE role = 'ADMIN')")
        ).scalar()

    # Pool the moderately-slow faker providers; these values repeating across
    # users is realistic anyway (many real users share a city/state/phone area).
    pool_size = min(1000, max(200, total // 20))
    city_pool = build_pool(fake.city, pool_size)
    state_pool = build_pool(fake.state, pool_size)
    address_pool = build_pool(lambda: fake.address().replace("\n", ", "), pool_size)
    phone_pool = build_pool(lambda: fake.phone_number()[:20], pool_size)
    image_pool = build_pool(lambda: fake.image_url(width=300, height=300), pool_size)

    def row_builder(i):
        idx = existing_count + i
        make_admin = (not has_admin) and i == 0

        created_at = fake.date_time_between(start_date="-2y", end_date="-30d")
        updated_at = fake.date_time_between(start_date=created_at, end_date="now")
        last_login = fake.date_time_between(start_date="-30d", end_date="now")

        provider = random.choice(["LOCAL", "GOOGLE"])
        google_id = fake.uuid4() if provider == "GOOGLE" else None

        # username/email stay per-row (need to be unique) but are cheap faker
        # calls, unlike address/paragraph-style providers.
        username = f"user_{idx:07d}_{fake.user_name()}"
        email = f"user_{idx:07d}_{fake.email()}"

        return {
            "username": username,
            "email": email,
            "password": "$2b$12$abcdefghijklmnopqrstuv",
            "role": "ADMIN" if make_admin else "CUSTOMER",
            "phone": pooled(phone_pool),
            "address": pooled(address_pool),
            "city": pooled(city_pool),
            "state": pooled(state_pool),
            "pincode": fake.postcode(),
            "profile_image": pooled(image_pool),
            "is_active": random.choice([True, True, True, False]),
            "is_email_verified": random.choice([True, True, False]),
            "last_login": last_login,
            "created_at": created_at,
            "updated_at": updated_at,
            "google_id": google_id,
            "provider": provider,
        }

    bulk_seed(
        engine=engine,
        table="users",
        columns=COLUMNS,
        row_builder=row_builder,
        items=list(range(total)),
        chunk_size=chunk_size,
        label="users",
    )

    print(f"📊 Total users : {get_total_count(engine, 'users'):,}")


if __name__ == "__main__":
    # Examples:
    #   python seed_users.py            -> 10,000 (default)
    #   python seed_users.py 100000     -> 100,000 via CLI arg
    #   SEED_COUNT=100000 python seed_users.py  -> same, via env var
    seed_users(get_seed_count(default=DEFAULT_USERS))