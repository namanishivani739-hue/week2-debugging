"""Sales Order Report Generator - FIXED version.

Reads an orders CSV, validates every row, applies a 10% discount to
orders of 1000 or more, totals revenue per customer and writes a report.
Every skipped row and every error is written to processing.log.

Usage:
    python fixed_script.py [orders.csv] [report.txt]
"""
import csv
import logging
import sys
from pathlib import Path

DISCOUNT_THRESHOLD = 1000   # orders of 1000 or more get a discount
DISCOUNT_RATE = 0.10

logger = logging.getLogger("sales_report")


def load_orders(path):
    """Read the CSV file and return a list of raw row dictionaries."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Orders file not found: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def parse_order(row, line_no):
    """Validate one row. Return (customer, quantity, price) or None if invalid."""
    try:
        customer = (row.get("customer") or "").strip()
        quantity = int(row["quantity"])
        price = float(row["price"])
    except (KeyError, TypeError, ValueError) as exc:
        logger.warning("Row %s skipped - bad or missing value (%r): %s", line_no, row, exc)
        return None
    if not customer:
        logger.warning("Row %s skipped - customer name is empty: %r", line_no, row)
        return None
    if quantity <= 0 or price <= 0:
        logger.warning("Row %s skipped - quantity and price must be positive: %r", line_no, row)
        return None
    return customer, quantity, price


def calculate_order_total(quantity, price):
    """Return quantity x price rounded to 2 decimals."""
    return round(quantity * price, 2)


def apply_discount(total):
    """Apply the 10% discount when the order total is 1000 or more."""
    if total >= DISCOUNT_THRESHOLD:
        return round(total * (1 - DISCOUNT_RATE), 2)
    return total


def summarize(rows):
    """Return (revenue_by_customer, valid_order_count)."""
    summary = {}
    valid_count = 0
    for line_no, row in enumerate(rows, start=2):  # line 1 is the header
        parsed = parse_order(row, line_no)
        if parsed is None:
            continue
        customer, quantity, price = parsed
        total = apply_discount(calculate_order_total(quantity, price))
        summary[customer] = round(summary.get(customer, 0) + total, 2)
        valid_count += 1
    return summary, valid_count


def average_order_value(summary, valid_count):
    """Total revenue divided by the number of valid orders (0 if none)."""
    if valid_count == 0:
        return 0.0
    return round(sum(summary.values()) / valid_count, 2)


def top_customer(summary):
    """Return the customer with the highest revenue, or None if empty."""
    if not summary:
        return None
    return max(summary, key=summary.get)


def write_report(summary, path):
    """Write one 'customer: total' line per customer."""
    with open(path, "w", encoding="utf-8") as handle:
        for customer, total in sorted(summary.items()):
            handle.write(f"{customer}: {total:.2f}\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    orders_path = argv[0] if len(argv) > 0 else "orders.csv"
    report_path = argv[1] if len(argv) > 1 else "report.txt"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler("processing.log", mode="w", encoding="utf-8"),
                  logging.StreamHandler(sys.stdout)],
    )
    try:
        rows = load_orders(orders_path)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1

    summary, valid_count = summarize(rows)
    logger.info("Rows read: %s | valid: %s | skipped: %s",
                len(rows), valid_count, len(rows) - valid_count)
    print("Customers:", len(summary))
    print("Average order value:", average_order_value(summary, valid_count))
    print("Top customer:", top_customer(summary))
    write_report(summary, report_path)
    logger.info("Report written to %s", report_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
