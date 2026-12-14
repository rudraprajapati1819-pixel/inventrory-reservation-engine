import unittest
import sqlite3
import tempfile
import os
import threading

from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor

import inventory


class TestInventory(unittest.TestCase):

    def setUp(self):
        self.original_dir = os.getcwd()
        self.temp_dir = tempfile.TemporaryDirectory()
        os.chdir(self.temp_dir.name)

        inventory.create_database()
        inventory.add_product("P101", "Rice Bag", 10)

    def tearDown(self):
        os.chdir(self.original_dir)
        self.temp_dir.cleanup()

    def get_inventory(self, product_id="P101"):
        conn = sqlite3.connect("inventory.db")
        try:
            return conn.execute("""
                SELECT total_stock, reserved_stock
                FROM inventory
                WHERE product_id = ?
            """, (product_id,)).fetchone()
        finally:
            conn.close()

    def get_active_reservations(self):
        conn = sqlite3.connect("inventory.db")
        try:
            return conn.execute("""
                SELECT COUNT(*)
                FROM reservations
                WHERE status = 'ACTIVE'
            """).fetchone()[0]
        finally:
            conn.close()

    def get_status(self, order_id):
        conn = sqlite3.connect("inventory.db")
        try:
            return conn.execute("""
                SELECT status FROM reservations
                WHERE order_id = ?
            """, (order_id,)).fetchone()[0]
        finally:
            conn.close()

    # TEST 1: Add product
    def test_add_product(self):
        inventory.add_product("P102", "Wheat Bag", 20)

        result = self.get_inventory("P102")

        self.assertEqual(result, (20, 0))
        print("\nAdd product test passed!")

    # TEST 2: 20 simultaneous orders
    def test_parallel_orders(self):
        total_orders = 20
        barrier = threading.Barrier(total_orders)

        def customer_order(number):
            barrier.wait(timeout=10)
            return inventory.reserve_stock(
                f"ORD{number:03d}", "P101", 1
            )

        with ThreadPoolExecutor(max_workers=total_orders) as executor:
            results = list(
                executor.map(customer_order, range(1, 21))
            )

        successful = sum(results)
        failed = total_orders - successful

        total_stock, reserved_stock = self.get_inventory()
        available_stock = total_stock - reserved_stock

        self.assertEqual(successful, 10)
        self.assertEqual(failed, 10)
        self.assertEqual(reserved_stock, 10)
        self.assertEqual(available_stock, 0)

        print("\nTotal orders:", total_orders)
        print("Successful orders:", successful)
        print("Failed orders:", failed)
        print("Reserved stock:", reserved_stock)
        print("Available stock:", available_stock)
        print("Concurrency test passed!")

    # TEST 3: Insufficient stock
    def test_insufficient_stock(self):
        result = inventory.reserve_stock("ORD011", "P101", 15)

        self.assertFalse(result)
        self.assertEqual(self.get_inventory()[1], 0)
        self.assertEqual(self.get_active_reservations(), 0)

        print("\nInsufficient stock test passed!")

    # TEST 4: Duplicate order
    def test_duplicate_order(self):
        first = inventory.reserve_stock("ORD012", "P101", 2)
        second = inventory.reserve_stock("ORD012", "P101", 2)

        self.assertTrue(first)
        self.assertFalse(second)
        self.assertEqual(self.get_inventory()[1], 2)
        self.assertEqual(self.get_active_reservations(), 1)

        print("\nDuplicate order test passed!")

    # TEST 5: Invalid quantity
    def test_invalid_quantity(self):
        result = inventory.reserve_stock("ORD013", "P101", 0)

        self.assertFalse(result)
        self.assertEqual(self.get_inventory()[1], 0)

        print("\nInvalid quantity test passed!")

    # TEST 6: Product not found
    def test_product_not_found(self):
        result = inventory.reserve_stock("ORD014", "UNKNOWN", 2)

        self.assertFalse(result)
        self.assertEqual(self.get_inventory()[1], 0)

        print("\nProduct not found test passed!")

    # TEST 7: Confirm order
    def test_confirm_order(self):
        inventory.reserve_stock("ORD016", "P101", 3)

        result = inventory.confirm_order("ORD016")

        self.assertTrue(result)
        self.assertEqual(self.get_inventory(), (7, 0))
        self.assertEqual(self.get_status("ORD016"), "CONFIRMED")

        print("\nConfirm order test passed!")

    # TEST 8: Cancel reservation
    def test_cancel_reservation(self):
        inventory.reserve_stock("ORD017", "P101", 4)

        result = inventory.cancel_reservation("ORD017")

        self.assertTrue(result)
        self.assertEqual(self.get_inventory(), (10, 0))
        self.assertEqual(self.get_status("ORD017"), "CANCELLED")

        print("\nCancel reservation test passed!")

    # TEST 9: Release expired reservation
    def test_release_expired_reservation(self):
        inventory.reserve_stock("ORD015", "P101", 3)

        expired_time = (
            datetime.now(timezone.utc) - timedelta(minutes=1)
        ).isoformat()

        conn = sqlite3.connect("inventory.db")
        try:
            conn.execute("""
                UPDATE reservations
                SET expires_at = ?
                WHERE order_id = ?
            """, (expired_time, "ORD015"))
            conn.commit()
        finally:
            conn.close()

        released = inventory.release_expired_reservations()

        self.assertEqual(released, 1)
        self.assertEqual(self.get_inventory(), (10, 0))
        self.assertEqual(self.get_status("ORD015"), "EXPIRED")
        self.assertEqual(self.get_active_reservations(), 0)

        print("\nExpired reservation test passed!")


if __name__ == "__main__":
    unittest.main(verbosity=2)