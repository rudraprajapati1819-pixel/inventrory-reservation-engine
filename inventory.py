import uuid
import sqlite3
from datetime import datetime, timedelta, timezone


DB_NAME = "inventory.db"
# Indian Standard Time (UTC + 5:30)
IST = timezone(timedelta(hours=5, minutes=30))


def format_ist(utc_timestamp):
    """Convert UTC timestamp into Indian Standard Time."""
    dt = datetime.fromisoformat(utc_timestamp)
    return dt.astimezone(IST).strftime("%d/%m/%Y %I:%M:%S %p")


def format_indian_number(number):
    """Format numbers using Indian comma grouping."""
    number = str(number)

    if len(number) <= 3:
        return number

    last_three = number[-3:]
    remaining = number[:-3]

    parts = []

    while len(remaining) > 2:
        parts.insert(0, remaining[-2:])
        remaining = remaining[:-2]

    if remaining:
        parts.insert(0, remaining)

    return ",".join(parts + [last_three])


def format_rupees(amount):
    """Format an amount using the Indian rupee symbol."""
    return "₹" + format_indian_number(amount)
RESERVATION_MINUTES = 15


# ==========================================
# 1. CREATE DATABASE AND TABLES
# ==========================================

def create_database():
    conn = sqlite3.connect(DB_NAME)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS inventory (
            product_id TEXT PRIMARY KEY,
            product_name TEXT NOT NULL,
            total_stock INTEGER NOT NULL CHECK(total_stock >= 0),
            reserved_stock INTEGER NOT NULL DEFAULT 0
                CHECK(reserved_stock >= 0)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS reservations (
            reservation_id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_id TEXT UNIQUE NOT NULL,
            product_id TEXT NOT NULL,
            quantity INTEGER NOT NULL CHECK(quantity > 0),
            status TEXT NOT NULL,
            expires_at TEXT NOT NULL,
            FOREIGN KEY(product_id) REFERENCES inventory(product_id)
        )
    """)

    conn.commit()
    conn.close()

    print("Database ready!")


# ==========================================
# 2. ADD PRODUCT
# ==========================================

def add_product(product_id, name, stock):

    if stock < 0:
        print("Stock cannot be negative!")
        return

    conn = sqlite3.connect(DB_NAME)

    try:
        conn.execute("""
            INSERT INTO inventory
            (product_id, product_name, total_stock, reserved_stock)
            VALUES (?, ?, ?, 0)
            ON CONFLICT(product_id) DO NOTHING
        """, (product_id, name, stock))

        conn.commit()
        print("Product added successfully!")

    except sqlite3.Error as error:
        conn.rollback()
        print("Product Error:", error)

    finally:
        conn.close()

def reserve_stock(order_id, product_id, quantity):

    if quantity <= 0:
        print("Invalid quantity!")
        return False

    conn = sqlite3.connect(DB_NAME, timeout=10)

    try:
        conn.execute("BEGIN IMMEDIATE")

        # Check duplicate order
        existing = conn.execute("""
            SELECT order_id FROM reservations
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if existing:
            print("Order already exists!")
            conn.rollback()
            return False

        # Check available stock
        product = conn.execute("""
            SELECT total_stock, reserved_stock
            FROM inventory
            WHERE product_id = ?
        """, (product_id,)).fetchone()

        if product is None:
            print("Product not found!")
            conn.rollback()
            return False

        available = product[0] - product[1]

        if quantity > available:
            print("Insufficient stock!")
            conn.rollback()
            return False

        # Update reserved stock
        conn.execute("""
            UPDATE inventory
            SET reserved_stock = reserved_stock + ?
            WHERE product_id = ?
        """, (quantity, product_id))

        # Set expiry time in UTC
        expiry = (
            datetime.now(timezone.utc)
            + timedelta(minutes=RESERVATION_MINUTES)
        ).isoformat()

        # Create reservation
        conn.execute("""
            INSERT INTO reservations
            (order_id, product_id, quantity, status, expires_at)
            VALUES (?, ?, ?, 'ACTIVE', ?)
        """, (order_id, product_id, quantity, expiry))

        conn.commit()

        print("Stock reserved successfully!")
        return True

    except sqlite3.Error as error:
        conn.rollback()
        print("Reservation Error:", error)
        return False

    finally:
        conn.close()
        


# ==========================================
# 4. CONFIRM ORDER
# ==========================================

def confirm_order(order_id):

    conn = sqlite3.connect(DB_NAME, timeout=10)

    try:
        conn.execute("BEGIN IMMEDIATE")

        reservation = conn.execute("""
            SELECT product_id, quantity, status, expires_at
            FROM reservations
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if reservation is None:
            print("Reservation not found!")
            conn.rollback()
            return False

        product_id, quantity, status, expires_at = reservation

        if status != "ACTIVE":
            print("Reservation is not active!")
            conn.rollback()
            return False

        # Check expiration
        expiry = datetime.fromisoformat(expires_at)
        current_time = datetime.now(timezone.utc)

        if expiry <= current_time:

            conn.execute("""
                UPDATE inventory
                SET reserved_stock = reserved_stock - ?
                WHERE product_id = ?
            """, (quantity, product_id))

            conn.execute("""
                UPDATE reservations
                SET status = 'EXPIRED'
                WHERE order_id = ?
            """, (order_id,))

            conn.commit()
            print("Reservation expired!")
            return False

      # Deduct confirmed stock
        cursor = conn.execute("""
            UPDATE inventory
            SET total_stock = total_stock - ?,
                reserved_stock = reserved_stock - ?
            WHERE product_id = ?
              AND total_stock >= ?
              AND reserved_stock >= ?
        """, (quantity, quantity, product_id, quantity, quantity))

        if cursor.rowcount != 1:
            raise ValueError("Stock update failed!")

        # Update reservation status
        cursor = conn.execute("""
            UPDATE reservations
            SET status = 'CONFIRMED'
            WHERE order_id = ?
              AND status = 'ACTIVE'
        """, (order_id,))

        if cursor.rowcount != 1:
            raise ValueError("Reservation status update failed!")

        conn.commit()

        print("Order confirmed successfully!")
        return True

        print("Order confirmed successfully!")
        return True

    except (sqlite3.Error, ValueError) as error:
        conn.rollback()
        print("Confirmation Error:", error)
        return False

    finally:
        conn.close()


# ==========================================
# 5. CANCEL RESERVATION
# ==========================================
def cancel_reservation(order_id):

    conn = sqlite3.connect(DB_NAME, timeout=10)

    try:
        conn.execute("BEGIN IMMEDIATE")

        reservation = conn.execute("""
            SELECT product_id, quantity, status, expires_at
            FROM reservations
            WHERE order_id = ?
        """, (order_id,)).fetchone()

        if reservation is None:
            print("Order ID not found!")
            conn.rollback()
            return False

        product_id, quantity, status, expires_at = reservation

        if status != "ACTIVE":
            print("Reservation cannot be cancelled!")
            conn.rollback()
            return False

        # Check expiration
        if datetime.fromisoformat(expires_at) <= datetime.now(timezone.utc):

            conn.execute("""
                UPDATE inventory
                SET reserved_stock = reserved_stock - ?
                WHERE product_id = ?
                  AND reserved_stock >= ?
            """, (quantity, product_id, quantity))

            conn.execute("""
                UPDATE reservations
                SET status = 'EXPIRED'
                WHERE order_id = ?
            """, (order_id,))

            conn.commit()
            print("Reservation expired!")
            return False

        # Release reserved stock only
        cursor = conn.execute("""
            UPDATE inventory
            SET reserved_stock = reserved_stock - ?
            WHERE product_id = ?
              AND reserved_stock >= ?
        """, (quantity, product_id, quantity))

        if cursor.rowcount != 1:
            raise ValueError("Reserved stock update failed!")

        # Update reservation status
        conn.execute("""
            UPDATE reservations
            SET status = 'CANCELLED'
            WHERE order_id = ?
              AND status = 'ACTIVE'
        """, (order_id,))

        conn.commit()

        print("Reservation cancelled successfully!")
        return True

    except (sqlite3.Error, ValueError) as error:
        conn.rollback()
        print("Cancellation Error:", error)
        return False

    finally:
        conn.close()


# ==========================================
# 6. RELEASE EXPIRED RESERVATIONS
# ==========================================

def release_expired_reservations():

    conn = sqlite3.connect(DB_NAME, timeout=10)

    try:
        conn.execute("BEGIN IMMEDIATE")

        current_time = datetime.now(timezone.utc).isoformat()

        expired = conn.execute("""
            SELECT reservation_id, product_id, quantity
            FROM reservations
            WHERE status = 'ACTIVE'
              AND expires_at <= ?
        """, (current_time,)).fetchall()

        for reservation in expired:

            reservation_id, product_id, quantity = reservation

            cursor = conn.execute("""
                UPDATE inventory
                SET reserved_stock = reserved_stock - ?
                WHERE product_id = ?
                  AND reserved_stock >= ?
            """, (quantity, product_id, quantity))

            if cursor.rowcount != 1:
                raise ValueError("Could not release expired stock!")

            conn.execute("""
                UPDATE reservations
                SET status = 'EXPIRED'
                WHERE reservation_id = ?
            """, (reservation_id,))

        conn.commit()

        print("Expired reservations released:", len(expired))
        return len(expired)

    except (sqlite3.Error, ValueError) as error:
        conn.rollback()
        print("Expiry Error:", error)
        return 0

    finally:
        conn.close()


# ==========================================
# 7. DISPLAY INVENTORY
# ==========================================

def show_inventory():

    conn = sqlite3.connect(DB_NAME)

    try:
        rows = conn.execute("""
            SELECT product_id, product_name,
                   total_stock, reserved_stock
            FROM inventory
        """).fetchall()

        print("\n========== INVENTORY ==========")

        for row in rows:

            product_id, name, total, reserved = row
            available = total - reserved

            print(f"\nProduct ID: {product_id}")
            print(f"Product Name: {name}")
            print(f"Total Stock: {total}")
            print(f"Reserved Stock: {reserved}")
            print(f"Available Stock: {available}")

        print("\n================================")

    finally:
        conn.close()


# ==========================================
# 8. RESERVATION EXPIRY
# ==========================================

def show_reservation_expiry(order_id):
    conn = sqlite3.connect(DB_NAME)

    try:
        result = conn.execute(
            "SELECT expires_at FROM reservations WHERE order_id=?",
            (order_id,)
        ).fetchone()

        if result:
            print("Reservation Expiry (IST):",
                  format_ist(result[0]))
        else:
            print("Reservation not found!")

    finally:
        conn.close()


# ==========================================
# 9. MAIN PROGRAM
# ==========================================

if __name__ == "__main__":
    print("LATEST INVENTORY CODE RUNNING!")
    create_database()

    add_product("P101", "Rice Bag", 50)
    add_product("P102", "Wheat Bag", 30)
    add_product("P103", "Oil Bottle", 100)

    print("\n--- IST RESERVATION TEST ---")

    result = reserve_stock("ORD_IST_TEST_002", "P101", 2)
    print("Reservation result:", result)

    show_reservation_expiry("ORD_IST_TEST_002")
    
    cancel_reservation("ORD_IST_TEST_002")

    # Day 4 cancellation demonstration
    order_id = f"DAY4-CANCEL-{uuid.uuid4().hex[:8]}"
    if reserve_stock(order_id, "P101", 5):
        cancel_reservation(order_id)

    show_inventory()
    print("IST:", format_ist("2026-12-11T06:30:00+00:00"))

    print("Number:", format_indian_number(100000))

    print("Rupees:", format_rupees(100000))