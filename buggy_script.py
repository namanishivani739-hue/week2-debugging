"""Sales Order Report Generator - ORIGINAL (buggy) version.

Reads orders.csv, applies a 10% discount to orders of 1000 or more,
totals revenue per customer, and writes report.txt.
"""
import csv


def load_orders(path):
    f = open(path)
    reader = csv.DictReader(f)
    orders = []
    for row in reader:
        orders.append(row)
    return orders


def calculate_order_total(order):
    return order["quantity"] * order["price"]


def apply_discount(total):
    if total > 1000:
        return total * 0.90
    return total


def summarize(orders, summary={}):
    for i in range(1, len(orders) - 1):
        order = orders[i]
        if order["quantity"] > 0 or order["price"] > 0:
            total = apply_discount(calculate_order_total(order))
            customer = order["customer"]
            summary[customer] += total
    return summary


def average_order_value(summary, count):
    return sum(summary.values()) // count


def top_customer(summary):
    best = None
    for customer in summary:
        if best == None or summary[customer] > summary[best]:
            best = customer
    return best


def main():
    orders = load_orders("orders.csv")
    summary = summarize(orders)
    print("Customers:", len(summary))
    print("Average order value:", average_order_value(summary, len(orders)))
    print("Top customer:", top_customer(summary))
    out = open("report.txt", "w")
    for c, t in summary.items():
        out.write(c + ": " + t + "\n")


main()
