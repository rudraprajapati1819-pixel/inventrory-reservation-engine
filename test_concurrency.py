import threading
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor

from inventory import create_database, add_product, reserve_stock, cancel_reservation

# Create database
create_database()

# Create a unique test product for every test run
stamp = int(time.time())
product_id = f"CT{stamp}"
stock = 10
total_orders = 20

add_product(product_id, "Concurrency Test Product", stock)

# Synchronize all 20 customers
barrier = threading.Barrier(total_orders)

def customer_order(number):
    order_id = f"CT-ORDER-{stamp}-{number}"

    barrier.wait()

    return reserve_stock(order_id, product_id, 1)

print("\nStarting 20 simultaneous orders...\n")

with ThreadPoolExecutor(max_workers=total_orders) as executor:
    results = list(
        executor.map(customer_order, range(total_orders))
    )

# Count successful reservations
success = sum(results)
failed = total_orders - success

# Check database stock
conn = sqlite3.connect("inventory.db")

row = conn.execute("""
    SELECT total_stock, reserved_stock
    FROM inventory
    WHERE product_id = ?
""", (product_id,)).fetchone()

conn.close()

total, reserved = row
available = total - reserved

print("\n========== TEST RESULTS ==========")
print("Total Orders:", total_orders)
print("Successful Orders:", success)
print("Failed Orders:", failed)
print("Total Stock:", total)
print("Reserved Stock:", reserved)
print("Available Stock:", available)

if success == 10 and total == 10 and reserved == 10:
    print("\nPASS: Overselling prevented!")
else:
    print("\nFAIL: Check concurrency logic!")

# Release test reservations
print("\nCleaning up test reservations...")

for number in range(total_orders):
    if results[number]:
        order_id = f"CT-ORDER-{stamp}-{number}"
        cancel_reservation(order_id)

print("\nConcurrency test completed!")