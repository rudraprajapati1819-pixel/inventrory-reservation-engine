import sqlite3
import time
import uuid

from datetime import datetime, timedelta, timezone

import inventory

inventory.create_database()

stamp = uuid.uuid4().hex[:8]
product_id = f"DAY5-{stamp}"
order_id = f"DAY5-ORDER-{stamp}"

# Add test product
inventory.add_product(product_id, "Day 5 Test Product", 5)

# Reserve 2 units
result = inventory.reserve_stock(order_id, product_id, 2)

if result:

    print("\nStock reserved successfully!")

    # Force reservation expiry for testing
    conn = sqlite3.connect("inventory.db")

    expired_time = (
        datetime.now(timezone.utc) - timedelta(seconds=5)
    ).isoformat()

    conn.execute("""
        UPDATE reservations
        SET expires_at = ?
        WHERE order_id = ?
    """, (expired_time, order_id))

    conn.commit()
    conn.close()

    print("Reservation expiry triggered!")
    print("Wait for background worker...")

    time.sleep(8)

    conn = sqlite3.connect("inventory.db")

    print("\nFinal reservation status:")

    print(conn.execute("""
        SELECT status FROM reservations
        WHERE order_id = ?
    """, (order_id,)).fetchone())

    print("\nFinal inventory:")

    print(conn.execute("""
        SELECT total_stock, reserved_stock
        FROM inventory
        WHERE product_id = ?
    """, (product_id,)).fetchone())

    conn.close()