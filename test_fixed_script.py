"""Automated tests for fixed_script.py  (run: python -m unittest -v)"""
import os
import tempfile
import unittest

import fixed_script as fs


class TestCalculations(unittest.TestCase):
    def test_total_is_numeric(self):
        self.assertEqual(fs.calculate_order_total(3, 10.5), 31.5)

    def test_no_discount_below_threshold(self):
        self.assertEqual(fs.apply_discount(999.99), 999.99)

    def test_discount_at_exact_threshold(self):          # boundary bug (> vs >=)
        self.assertEqual(fs.apply_discount(1000), 900.0)

    def test_discount_above_threshold(self):
        self.assertEqual(fs.apply_discount(1500), 1350.0)


class TestValidation(unittest.TestCase):
    def test_valid_row(self):
        row = {"customer": " Alice ", "quantity": "2", "price": "10.5"}
        self.assertEqual(fs.parse_order(row, 2), ("Alice", 2, 10.5))

    def test_non_numeric_quantity(self):
        self.assertIsNone(fs.parse_order({"customer": "Bob", "quantity": "abc", "price": "5"}, 2))

    def test_negative_quantity(self):                     # and/or bug
        self.assertIsNone(fs.parse_order({"customer": "Dave", "quantity": "-2", "price": "10"}, 2))

    def test_zero_quantity(self):
        self.assertIsNone(fs.parse_order({"customer": "Eve", "quantity": "0", "price": "5"}, 2))

    def test_empty_customer(self):
        self.assertIsNone(fs.parse_order({"customer": "", "quantity": "2", "price": "10"}, 2))

    def test_missing_column(self):
        self.assertIsNone(fs.parse_order({"customer": "Zed", "price": "10"}, 2))


class TestSummary(unittest.TestCase):
    ROWS = [
        {"customer": "Alice", "quantity": "2", "price": "10.50"},
        {"customer": "Alice", "quantity": "4", "price": "250.00"},
        {"customer": "Bob", "quantity": "abc", "price": "20"},
    ]

    def test_first_and_last_rows_are_counted(self):      # off-by-one bug
        summary, count = fs.summarize(self.ROWS)
        self.assertEqual(count, 2)
        self.assertEqual(summary["Alice"], 921.0)

    def test_state_not_shared_between_calls(self):       # mutable default bug
        fs.summarize(self.ROWS)
        summary, _ = fs.summarize(self.ROWS)
        self.assertEqual(summary["Alice"], 921.0)

    def test_average_uses_true_division(self):           # // bug
        self.assertEqual(fs.average_order_value({"A": 10}, 4), 2.5)

    def test_average_with_no_orders(self):               # ZeroDivisionError
        self.assertEqual(fs.average_order_value({}, 0), 0.0)

    def test_top_customer_empty(self):
        self.assertIsNone(fs.top_customer({}))


class TestFiles(unittest.TestCase):
    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            fs.load_orders("does_not_exist.csv")

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = os.path.join(tmp, "o.csv")
            out = os.path.join(tmp, "r.txt")
            with open(src, "w") as f:
                f.write("order_id,customer,quantity,price\n1,Amy,2,5\n")
            rows = fs.load_orders(src)
            summary, count = fs.summarize(rows)
            fs.write_report(summary, out)
            with open(out) as f:
                self.assertEqual(f.read(), "Amy: 10.00\n")


if __name__ == "__main__":
    unittest.main()
