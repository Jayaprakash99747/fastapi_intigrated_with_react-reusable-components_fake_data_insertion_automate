import os
import random
import sys
from datetime import datetime
from sqlalchemy import text
from database import engine
from fake_data import  fake
from faster_data_insert_utils import bulk_seed, get_total_count, auto_chunk_size

COLUMNS = [
    "order_id", "provider", "amount", "currency", "status",
    "provider_order_id", "provider_payment_id", "provider_signature",
    "stripe_payment_intent_id", "stripe_customer_id", "stripe_charge_id",
    "refund_id", "refunded_amount", "refund_reason", "refunded_at",
    "failure_reason", "webhook_received", "webhook_payload",
    "paid_at", "created_at", "updated_at",
]

FAILURE_REASONS = ["Insufficient funds", "Card declined", "Bank rejected"]


def seed_payments(order_limit: int = None):
    """
    Create one payment per order that doesn't already have one.

    Like inventory.py/order_items.py, this is a "fill the gap" seeder — the
    original looped over EVERY order unconditionally, so re-running it would
    create duplicate payment rows on orders that already had one.
    `order_limit` is optional, for testing on a subset of pending orders.
    """
    print("Generating payments...")

    with engine.begin() as conn:
        # Fetch actual enum values from DB — never hardcode (kept from
        # original, this part was already correct).
        providers = [
            row[0]
            for row in conn.execute(text("SELECT unnest(enum_range(NULL::paymentprovider))"))
        ]
        statuses = [
            row[0]
            for row in conn.execute(text("SELECT unnest(enum_range(NULL::paymentstatus))"))
        ]
        order_ids = [row[0] for row in conn.execute(text("SELECT id FROM orders"))]
        orders_with_payment = {
            row[0] for row in conn.execute(text("SELECT DISTINCT order_id FROM payments"))
        }

    print(f"Valid providers: {providers}")
    print(f"Valid statuses:  {statuses}")

    if not order_ids:
        print("⚠️  No orders found — seed orders before payments.")
        return
    if not providers or not statuses:
        print("⚠️  Missing paymentprovider/paymentstatus enum values — check your schema.")
        return

    pending_orders = [oid for oid in order_ids if oid not in orders_with_payment]

    if order_limit is not None:
        pending_orders = pending_orders[:order_limit]

    if not pending_orders:
        print("✅ Every order already has a payment — nothing to do.")
        return

    def row_builder(oid):
        now = datetime.utcnow()
        amount = round(random.uniform(500, 15000), 2)
        status = random.choice(statuses)

        return {
            "order_id": oid,
            "provider": random.choice(providers),
            "amount": amount,
            "currency": "INR",
            "status": status,
            "provider_order_id": f"order_{fake.uuid4()[:12]}",
            "provider_payment_id": f"pay_{fake.uuid4()[:12]}",
            "provider_signature": fake.uuid4().replace("-", ""),
            "stripe_payment_intent_id": None,
            "stripe_customer_id": None,
            "stripe_charge_id": None,
            "refund_id": None,
            "refunded_amount": 0.00,
            "refund_reason": None,
            "refunded_at": None,
            "failure_reason": random.choice(FAILURE_REASONS) if status == "FAILED" else None,
            "webhook_received": True,
            "webhook_payload": None,
            "paid_at": fake.date_time_this_year() if status == "SUCCESS" else None,
            "created_at": now,
            "updated_at": now,
        }

    bulk_seed(
        engine=engine,
        table="payments",
        columns=COLUMNS,
        row_builder=row_builder,
        items=pending_orders,
        chunk_size=auto_chunk_size(len(pending_orders)),
        label="payments",
    )

    print(f"📊 Total payments : {get_total_count(engine, 'payments'):,}")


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
    #   python payments.py            -> fills payments for all pending orders
    #   python payments.py 500        -> only the first 500 pending orders
    #   SEED_COUNT=500 python payments.py  -> same, via env var
    seed_payments(_resolve_limit())