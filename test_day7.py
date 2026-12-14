import unittest
import tempfile
import os
import sqlite3

import inventory


class TestDay7(unittest.TestCase):

    def setUp(self):
        self.original_dir = os.getcwd()
        self.temp_dir = tempfile.TemporaryDirectory()
        os.chdir(self.temp_dir.name)

        inventory.create_database()
        inventory.add_product("P101", "Rice Bag", 10)

    def tearDown(self):
        os.chdir(self.original_dir)
        self.temp_dir.cleanup()

    def get_stock(self):
        conn = sqlite3.connect("inventory.db")
        try:
            return conn.execute("""
                SELECT total_stock, reserved_stock
                FROM inventory
                WHERE product_id = 'P101'
            """).fetchone()
        finally:
            conn.close()

    # TEST 1: Confirmation
    def test_confirmation(self):
        inventory.reserve_stock("D7-001", "P101", 3)

        result = inventory.confirm_order("D7-001")

        self.assertTrue(result)
        self.assertEqual(self.get_stock(), (7, 0))

    # TEST 2: Cancellation
    def test_cancellation(self):
        inventory.reserve_stock("D7-002", "P101", 4)

        result = inventory.cancel_reservation("D7-002")

        self.assertTrue(result)
        self.assertEqual(self.get_stock(), (10, 0))

    # TEST 3: Duplicate cancellation
    def test_duplicate_cancellation(self):
        inventory.reserve_stock("D7-003", "P101", 2)

        first = inventory.cancel_reservation("D7-003")
        second = inventory.cancel_reservation("D7-003")

        self.assertTrue(first)
        self.assertFalse(second)
        self.assertEqual(self.get_stock(), (10, 0))

    # TEST 4: Duplicate confirmation
    def test_duplicate_confirmation(self):
        inventory.reserve_stock("D7-004", "P101", 2)

        first = inventory.confirm_order("D7-004")
        second = inventory.confirm_order("D7-004")

        self.assertTrue(first)
        self.assertFalse(second)
        self.assertEqual(self.get_stock(), (8, 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)