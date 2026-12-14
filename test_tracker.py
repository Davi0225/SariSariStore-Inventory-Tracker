# test_tracker.py
# Runs each documented test case and prints expected vs. actual results.
# Usage: python test_tracker.py

import builtins
import contextlib
import io
import os
import sqlite3
import subprocess
import sys
import tempfile
from unittest import mock

import inventory
import storage
import main

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def check(test_id, scenario, test_input, expected, run):
    """Run one test. `run` returns the actual result; errors are captured."""
    try:
        actual = run()
    except Exception as error:  # the test itself records which error was raised
        actual = f"{type(error).__name__}: {error}"
    status = "Pass" if actual == expected else "FAIL"
    results.append((test_id, scenario, test_input, expected, actual, status))


def fresh_products():
    return {"Coke": {"price": 15.0, "stock": 6}}


# T01 - valid product is added
def t01():
    products = {}
    inventory.add_product(products, "Coke", 15.0, 6)
    return products
check("T01", "Add a valid product", 'add_product("Coke", 15.0, 6)',
      {"Coke": {"price": 15.0, "stock": 6}}, t01)


# T02 - normal sale
def t02():
    products = fresh_products()
    result = inventory.record_sale(products, "coke", 3)
    return result, products["Coke"]["stock"]
check("T02", "Normal sale (name in lowercase)", 'record_sale("coke", 3), stock was 6',
      (("Coke", 45.0), 3), t02)


# T03 - boundary: sell exactly the remaining stock
def t03():
    products = fresh_products()
    inventory.record_sale(products, "Coke", 6)
    return products["Coke"]["stock"]
check("T03", "Boundary: sell all remaining stock", 'record_sale("Coke", 6), stock was 6',
      0, t03)


# T04 - boundary: one more than the stock
def t04():
    products = fresh_products()
    try:
        inventory.record_sale(products, "Coke", 7)
    except ValueError as error:
        return str(error), products["Coke"]["stock"]
    return "no error", products["Coke"]["stock"]
check("T04", "Boundary: sell 1 more than the stock", 'record_sale("Coke", 7), stock was 6',
      ("Not enough stock. Only 6 left", 6), t04)


# T05 - invalid input: negative price
def t05():
    products = {}
    try:
        inventory.add_product(products, "Pen", -5.0, 10)
    except ValueError as error:
        return str(error), len(products)
    return "no error", len(products)
check("T05", "Invalid: negative price", 'add_product("Pen", -5.0, 10)',
      ("Price must be greater than 0", 0), t05)


# T06 - low-stock boundary (limit is 5)
def t06():
    products = {"A": {"price": 1.0, "stock": 5}, "B": {"price": 1.0, "stock": 6}}
    return inventory.low_stock_items(products)
check("T06", "Boundary: low-stock limit of 5", "stock 5 and stock 6",
      [("A", 5)], t06)


# T07 - missing file
def t07():
    with tempfile.TemporaryDirectory() as folder:
        return storage.load_products(os.path.join(folder, "nothing.db"))
check("T07", "No database yet starts empty", "load_products() with no database file",
      ({}, 0), t07)


# T08 - save then load gives the same data
def t08():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "store.db")
        original = {"Skyflakes": {"price": 8.5, "stock": 20},
                    "Coke": {"price": 15.0, "stock": 6}}
        storage.save_products(original, path)
        loaded, skipped = storage.load_products(path)
        return loaded == original, skipped
check("T08", "Save then load keeps the records in the database", "save_products then load_products",
      (True, 0), t08)


# T09 - the database itself rejects invalid data and duplicate names
def t09():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "store.db")
        storage.save_products({"Coke": {"price": 15.0, "stock": 6}}, path)
        conn = sqlite3.connect(path)
        outcomes = []
        for sql in ("INSERT INTO products (name, price, stock) VALUES ('Pen', -5, 10)",
                    "INSERT INTO products (name, price, stock) VALUES ('COKE', 15, 6)"):
            try:
                conn.execute(sql)
                outcomes.append("accepted")
            except sqlite3.IntegrityError:
                outcomes.append("rejected")
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        conn.close()
        return outcomes, count
check("T09", "Database rejects bad data and duplicate names",
      "INSERT price -5, then INSERT 'COKE' when 'Coke' exists",
      (["rejected", "rejected"], 1), t09)


# T10 - daily summary
def t10():
    sales = [
        {"date": "2026-11-13", "name": "Coke", "qty": 3, "total": 45.0},
        {"date": "2026-11-13", "name": "Skyflakes", "qty": 4, "total": 34.0},
        {"date": "2026-11-12", "name": "Coke", "qty": 9, "total": 135.0},
    ]
    return inventory.daily_summary(sales, "2026-11-13")
check("T10", "Daily summary ignores other days", "3 sales, 2 on 2026-11-13",
      (2, 79.0, "Skyflakes", 4), t10)


# T11 - non-numeric text where a number is expected
def t11():
    answers = iter(["five", "3"])
    buffer = io.StringIO()
    with mock.patch.object(builtins, "input", lambda prompt="": next(answers)):
        with contextlib.redirect_stdout(buffer):
            value = main.ask_number("Quantity: ", int)
    return value, buffer.getvalue().strip()
check("T11", "Invalid: letters typed for quantity", 'user types "five" then "3"',
      (3, "Please enter a valid number."), t11)


# T12 - importing main must not start the menu (the other real bug)
def t12():
    done = subprocess.run([sys.executable, "-c", "import main"], cwd=HERE,
                          stdin=subprocess.DEVNULL, capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr
check("T12", "Importing main.py does not start the menu", "python -c \"import main\"",
      (0, "", ""), t12)


# T13 - whole program, run twice, to confirm records persist between runs
def t13():
    with tempfile.TemporaryDirectory() as folder:
        script = os.path.join(HERE, "main.py")
        first = "1\nCoke\n15\n6\n3\nCoke\n2\n7\n"
        subprocess.run([sys.executable, script], cwd=folder, input=first,
                       capture_output=True, text=True)
        second = subprocess.run([sys.executable, script], cwd=folder, input="2\n7\n",
                                capture_output=True, text=True)
        line = [l for l in second.stdout.splitlines() if l.startswith("Coke")]
        return line[0].split() if line else "Coke not found"
check("T13", "Records persist after closing and reopening",
      "run 1: add Coke 15.00 x6, sell 2; run 2: view products",
      ["Coke", "15.00", "4"], t13)


# T14 - sales are saved in the database and read back with the product name
def t14():
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "store.db")
        storage.save_products({"Coke": {"price": 15.0, "stock": 3}}, path)
        sale = {"date": "2026-11-13", "name": "Coke", "qty": 3, "total": 45.0}
        storage.append_sale(sale, path)
        loaded, skipped = storage.load_sales(path)
        return loaded == [sale], skipped
check("T14", "Sales are saved and loaded", "append_sale then load_sales",
      (True, 0), t14)


# ---- print the results as a Markdown table ----
print("| Test ID | Scenario | Input | Expected result | Actual result | Status |")
print("|---|---|---|---|---|---|")
for row in results:
    print("| " + " | ".join(str(cell).replace("|", "\\|") for cell in row) + " |")
failed = [r[0] for r in results if r[5] != "Pass"]
print()
print(f"{len(results) - len(failed)} of {len(results)} passed." +
      (f" Failed: {', '.join(failed)}" if failed else ""))
