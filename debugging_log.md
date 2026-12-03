# Debugging Log - Week 2: Debugging and Troubleshooting Python Applications

**Intern:** Namani Shivani  |  **Script:** Sales Order Report Generator  |  **Python:** 3.12
**Files:** `buggy_script.py` (original) -> `fixed_script.py` (corrected) | data: `orders.csv` | tests: `test_fixed_script.py`

## 1. Task Summary
The script reads `orders.csv`, applies a 10% discount to orders of **1000 or more**, totals revenue per customer,
prints the number of customers, the average order value and the top customer, and writes `report.txt`.
It crashed on the first run and, even after the crashes were fixed, still produced wrong numbers.

## 2. Method (how I debugged)
1. **Initial code review** - read the file top to bottom and flagged risky areas: file I/O, loops, conditionals, arithmetic.
2. **Reproduce** - ran the script; recorded the exact error message.
3. **Hypothesis** - wrote down the likely root cause before touching code.
4. **Isolate** - used `print()` checks and Python's `pdb` debugger to inspect variables.
5. **Fix one bug at a time**, re-ran after every fix (so a new error could not hide behind an old one).
6. **Validate** - checked results by hand and with 17 automated `unittest` tests.
7. **Optimise** - refactored for readability without changing intended behaviour.

## 3. Bug Report (12 bugs found)

| # | Where | Symptom / error message | Root cause | Fix |
|---|-------|--------------------------|-----------|-----|
| 1 | `summarize` | `TypeError: '>' not supported between instances of 'str' and 'int'` | `csv.DictReader` returns every value as a string | Convert with `int()` / `float()` when validating each row |
| 2 | `load_orders` | `ValueError: invalid literal for int() with base 10: 'abc'` | Dirty data row (`quantity = abc`) | Wrap conversion in `try/except`, log and skip the row |
| 3 | `summarize` | `KeyError: 'Bob'` | `summary[customer] += total` on a key that does not exist yet | `summary.get(customer, 0) + total` |
| 4 | `main` | `TypeError: can only concatenate str (not "float") to str`; `report.txt` was empty | Added `str + float`; file opened but never closed so nothing was flushed | f-string `f"{c}: {t:.2f}"` and `with open(...)` |
| 5 | `summarize` | First (order 1) and last (order 10) orders silently ignored | `range(1, len(orders) - 1)` - off-by-one | Iterate over every row: `for row in rows` |
| 6 | `summarize` | `Dave: -20.0` and `Eve: 0.0` appeared in the report | `or` used instead of `and` (one positive number let bad rows through) | Reject rows unless quantity > 0 **and** price > 0 |
| 7 | `apply_discount` | Order of exactly 1000 was not discounted (Alice total 1000.0, expected 900) | Boundary error: `>` instead of `>=` | `if total >= 1000` (constant `DISCOUNT_THRESHOLD`) |
| 8 | `summarize` | Totals carry over between calls (state leaks) | Mutable default argument `summary={}` is created once and shared | Create a fresh `{}` inside the function |
| 9 | `average_order_value` | Average printed `383.0` (wrong, whole number) | Floor division `//` and wrong divisor `len(orders)` (all rows, not valid orders) | True division `/` by the count of **valid** orders |
| 10 | `average_order_value` | Would raise `ZeroDivisionError` on empty or all-invalid input | No guard for zero | `if valid_count == 0: return 0.0` |
| 11 | `summarize` | A report line `: 20.00` for a blank customer | Empty customer names accepted | Validate `customer.strip()` is not empty |
| 12 | `load_orders` / `main` | Crash with traceback if file is missing; file handle left open; `main()` runs on import; `== None` | No error handling, no `with`, no `__main__` guard, non-idiomatic None check | `FileNotFoundError` handling + `with`; `if __name__ == "__main__":`; `is None` / `if not summary` |

## 4. Hypotheses Tracked
- H1: "CSV values are numbers" -> **false**, they are strings (Bug 1).
- H2: "Data is clean" -> **false**, rows 5, 6, 7, 8 are invalid (Bugs 2, 6, 11).
- H3: "Every customer already exists in the dict" -> **false** (Bug 3).
- H4: "The loop covers all rows" -> **false**, pdb showed the first loop item was `order_id 2` (Bug 5).
- H5: "Average is revenue / orders" -> **false**, `//` and the wrong divisor (Bug 9).

## 5. Run-by-run evidence (after each fix)
| Run | Output / error |
|-----|----------------|
| Original | `TypeError: '>' not supported between instances of 'str' and 'int'` |
| + fix 1 | `ValueError: invalid literal for int() with base 10: 'abc'` |
| + fix 2 | `KeyError: 'Bob'` |
| + fix 3 | `TypeError: can only concatenate str (not "float") to str` (empty report.txt) |
| + fix 4 | Runs, but **wrong**: `Customers: 7`, `Average: 383.0`, report contains `Dave: -20.0`, `Eve: 0.0`, `: 20.0`, Alice 1000.0 |
| + fixes 5-9 | Better but still wrong: `Customers: 5`, `Average: 382.27`, blank customer still present |
| + fixes 10-12 (final) | `Customers: 4`, `Average: 570.07`, `Top customer: Charlie`, 4 bad rows logged and skipped |

## 6. pdb session (isolating the off-by-one and the KeyError)
```
(Pdb) b summarize          # breakpoint on the function
(Pdb) c
> summarize()  -> for i in range(1, len(orders) - 1):
(Pdb) n ; n
> summarize()  -> if order["quantity"] > 0 or order["price"] > 0:
(Pdb) p order
{'order_id': '2', 'customer': 'Bob', 'quantity': 3, 'price': 200.0}   # order 1 was skipped!
(Pdb) p summary
{}                         # empty -> summary[customer] += total raises KeyError
```

## 7. Code before and after (key changes)
**Discount and boundary**
```python
# BEFORE                           # AFTER
if total > 1000:                   if total >= DISCOUNT_THRESHOLD:
    return total * 0.90                return round(total * (1 - DISCOUNT_RATE), 2)
```
**Loop, condition, and dictionary**
```python
# BEFORE
def summarize(orders, summary={}):
    for i in range(1, len(orders) - 1):
        order = orders[i]
        if order["quantity"] > 0 or order["price"] > 0:
            summary[customer] += total

# AFTER
def summarize(rows):
    summary, valid_count = {}, 0
    for line_no, row in enumerate(rows, start=2):
        parsed = parse_order(row, line_no)      # validates quantity > 0 AND price > 0
        if parsed is None:
            continue
        summary[customer] = round(summary.get(customer, 0) + total, 2)
```
**Average**
```python
# BEFORE                                         # AFTER
return sum(summary.values()) // count            if valid_count == 0: return 0.0
                                                 return round(sum(summary.values()) / valid_count, 2)
```
**File handling**
```python
# BEFORE                          # AFTER
f = open(path)                    with path.open(newline="", encoding="utf-8") as handle:
...                                   return list(csv.DictReader(handle))
```

## 8. Code Optimisation (behaviour unchanged)
- Split work into small single-purpose functions: `parse_order`, `calculate_order_total`, `apply_discount`, `summarize`, `write_report`.
- Named constants `DISCOUNT_THRESHOLD`, `DISCOUNT_RATE` instead of magic numbers.
- Used `logging` (writes `processing.log`) instead of silent failures; `max(summary, key=summary.get)` for the top customer.
- Added docstrings, `with` blocks, `main(argv)` with exit codes and a `__main__` guard (script is now importable and testable).

## 9. Validation
- Hand check: Alice = 21.00 + 900.00 (4 x 250 = 1000, discounted) + 49.50 = **970.50**; Bob 600.00; Charlie 1500 x 0.9 = **1350.00**; Frank 499.95.
- Revenue 3420.45 / 6 valid orders = **570.07** average. Top customer = Charlie.
- 4 invalid rows (abc quantity, negative, zero, blank customer) logged as warnings in `processing.log`.
- `python -m unittest -v` -> **Ran 17 tests ... OK** (each major bug has a regression test).
- Missing-file run: logs `ERROR Orders file not found` and exits with code 1 instead of a traceback.

## 10. Lessons Learned
- Read the error from the bottom of the traceback up; fix one bug at a time and re-run.
- Never trust input data: validate type, range and emptiness.
- Silent bugs (off-by-one, `or`/`and`, boundaries) need tests, because they never crash.
- Avoid mutable default arguments; use `with` for files; use `/` for averages.
